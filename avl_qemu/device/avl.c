/*
 * Copyright 2025 Apheleia
 *
 * Description:
 * Apheleia Verification Library QEMU memory hook device
 *
 * A bus-less device, so it can be added to any machine of any architecture.
 * It maps the ranges of its map file into the system memory and forwards
 * accesses to them to AVL.
 *
 * AVL can also raise events, which do not wait for an access of the guest.
 * They arrive on their own pipe and drive interrupt lines of the interrupt
 * controller of the machine.
 */

#include "qemu/osdep.h"
#include "hw/qdev-core.h"
#include "hw/qdev-properties.h"
#include "hw/irq.h"
#include "hw/isa/isa.h"
#include "qapi/error.h"
#include "qemu/error-report.h"
#include "qemu/notify.h"
#include "qemu/main-loop.h"
#include "sysemu/sysemu.h"
#include "exec/memory.h"
#include "exec/address-spaces.h"
#include <fcntl.h>
#include <unistd.h>

#define TYPE_AVL_DEVICE "avl-hook"
#define MAX_REGIONS 16
#define MAX_IRQS 64

OBJECT_DECLARE_SIMPLE_TYPE(AvlDevice, AVL_DEVICE)

/*
 * 28-byte packet matching Python: struct.unpack('<QIIQI', data)
 * addr (8), size (4), type (4), data (8), region_id (4)
 */
typedef struct {
    uint64_t addr;
    uint32_t size;
    uint32_t type;      /* 1: Read, 2: Write, 3: Flush */
    uint64_t data;
    uint32_t region_id;
} __attribute__((packed)) AccessPacket;

typedef struct {
    uint32_t success;
    uint64_t data;
} __attribute__((packed)) ResponsePacket;

/*
 * 12-byte packet matching Python: struct.pack('<III', type, id, value)
 * For an interrupt the id is the line and the value is its level
 */
typedef struct {
    uint32_t type;      /* 1: Interrupt */
    uint32_t id;
    uint32_t value;
} __attribute__((packed)) EventPacket;

typedef struct AvlRegion {
    MemoryRegion mr;
    uint64_t base_addr;
    uint32_t id;
    struct AvlDevice *parent;
} AvlRegion;

struct AvlDevice {
    DeviceState parent_obj;
    char *file_path;
    int out_fd;
    int in_fd;
    AvlRegion regions[MAX_REGIONS];
    int num_regions;
    Notifier exit_notifier;

    /* Events: the pipe, a packet which has not arrived in full, and the interrupt lines */
    char *event_path;
    int event_fd;
    uint8_t event_buf[sizeof(EventPacket)];
    size_t event_len;
    char *irqchip;
    uint32_t irq_base;
    uint32_t num_irqs;
    qemu_irq irqs[MAX_IRQS];
};

/* Set once the link to AVL has failed - nothing more is sent */
static bool avl_link_down;

/*
 * Transfer exactly len bytes, retrying on EINTR and short transfers.
 * Returns false on error or end of file.
 */
static bool avl_xfer(int fd, void *buf, size_t len, bool is_write) {
    uint8_t *p = buf;

    while (len > 0) {
        errno = 0;
        ssize_t n = is_write ? write(fd, p, len) : read(fd, p, len);

        if (n < 0 && errno == EINTR) {
            continue;
        }
        if (n <= 0) {
            return false;
        }
        p += n;
        len -= n;
    }
    return true;
}

/*
 * The link to AVL is broken: the guest cannot continue on invented data,
 * so report and exit. AVL treats the exit code as a failure.
 */
static void avl_link_fail(const char *what, hwaddr addr) {
    error_report("avl-hook: %s failed at 0x%" HWADDR_PRIx ": %s",
                 what, addr, errno ? strerror(errno) : "pipe closed");
    avl_link_down = true;
    exit(1);
}

/*
 * Apply every event AVL has sent. Called with the BQL held: by the main loop
 * when the pipe is readable, and by a load once it has its response.
 */
static void avl_event_drain(void *opaque) {
    AvlDevice *s = opaque;

    if (s->event_fd < 0) {
        return;
    }

    for (;;) {
        ssize_t n = read(s->event_fd, s->event_buf + s->event_len,
                         sizeof(s->event_buf) - s->event_len);

        if (n < 0 && errno == EINTR) {
            continue;
        }
        if (n <= 0) {
            /* Nothing more to read. AVL keeps the pipe open, so it has no end */
            return;
        }

        s->event_len += n;
        if (s->event_len < sizeof(s->event_buf)) {
            continue;
        }
        s->event_len = 0;

        EventPacket ev;
        memcpy(&ev, s->event_buf, sizeof(ev));

        if (ev.type != 1 || ev.id >= s->num_irqs) {
            error_report("avl-hook: unknown event (type %u, id %u) from AVL",
                         ev.type, ev.id);
            avl_link_down = true;
            exit(1);
        }
        qemu_set_irq(s->irqs[ev.id], ev.value != 0);
    }
}

static uint64_t avl_read(void *opaque, hwaddr addr, unsigned size) {
    AvlRegion *region = (AvlRegion *)opaque;
    AvlDevice *s = region->parent;

    AccessPacket req = {
        .addr = region->base_addr + addr,
        .size = size,
        .type = 1,
        .data = 0,
        .region_id = region->id
    };
    ResponsePacket res = {0};

    if (!avl_xfer(s->out_fd, &req, sizeof(req), true)) {
        avl_link_fail("read request", req.addr);
    }

    /* Synchronous block: Wait for Python to send 12-byte response */
    if (!avl_xfer(s->in_fd, &res, sizeof(res), false)) {
        avl_link_fail("read response", req.addr);
    }
    if (!res.success) {
        error_report("avl-hook: read at 0x%" PRIx64 " rejected by AVL", req.addr);
        avl_link_down = true;
        exit(1);
    }

    /*
     * AVL sends the events it has before the response. Applying them here
     * means the guest sees them before the instruction after the load.
     */
    avl_event_drain(s);

    return res.data;
}

static void avl_write(void *opaque, hwaddr addr, uint64_t val, unsigned size) {
    AvlRegion *region = (AvlRegion *)opaque;
    AvlDevice *s = region->parent;

    AccessPacket req = {
        .addr = region->base_addr + addr,
        .size = size,
        .type = 2,
        .data = val,
        .region_id = region->id
    };

    if (!avl_xfer(s->out_fd, &req, sizeof(req), true)) {
        avl_link_fail("write request", req.addr);
    }
}

/*
 * QEMU is exiting. AVL may still be working on accesses which QEMU did not
 * wait for, so ask it to flush and block until it answers. QEMU therefore
 * cannot exit until every access has completed.
 */
static void avl_exit_notify(Notifier *n, void *data) {
    AvlDevice *s = container_of(n, AvlDevice, exit_notifier);
    AccessPacket req = { .type = 3 };
    ResponsePacket res = {0};

    if (avl_link_down || s->out_fd < 0 || s->in_fd < 0) {
        return;
    }

    if (!avl_xfer(s->out_fd, &req, sizeof(req), true) ||
        !avl_xfer(s->in_fd, &res, sizeof(res), false)) {
        error_report("avl-hook: flush at exit failed: %s",
                     errno ? strerror(errno) : "pipe closed");
    }
}

static const MemoryRegionOps avl_ops = {
    .read = avl_read,
    .write = avl_write,
    .endianness = DEVICE_NATIVE_ENDIAN,
    .valid = {
        .min_access_size = 1,
        .max_access_size = 8,
    },
    /* Without this QEMU splits a 64-bit access into two of 32 bits */
    .impl = {
        .min_access_size = 1,
        .max_access_size = 8,
    },
};

static void avl_realize(DeviceState *dev, Error **errp) {
    AvlDevice *s = AVL_DEVICE(dev);
    char out_path[256], in_path[256];
    uint64_t addr[MAX_REGIONS], size[MAX_REGIONS];
    uint64_t a, sz;
    int n = 0;

    s->out_fd = -1;
    s->in_fd = -1;
    s->event_fd = -1;
    s->event_len = 0;
    s->num_regions = 0;

    /* Find the interrupt lines before anything is opened or mapped */
    if (s->event_path) {
        bool ambiguous = false;
        Object *chip = s->irqchip ? object_resolve_path_type("", s->irqchip, &ambiguous) : NULL;

        if (!chip || ambiguous) {
            error_setg(errp, "avl-hook: 'events' needs 'irqchip', the type of the one interrupt controller or ISA bus of the machine (%s)",
                       !s->irqchip ? "not set" : ambiguous ? "more than one found" : "not found");
            return;
        }
        if (s->num_irqs == 0 || s->num_irqs > MAX_IRQS) {
            error_setg(errp, "avl-hook: 'num-irqs' must be 1 to %d", MAX_IRQS);
            return;
        }
        if (object_dynamic_cast(chip, TYPE_ISA_BUS)) {
            /* An x86 PC: the lines are the interrupts of the ISA bus, which reach the PIC and the I/O APIC */
            if (s->irq_base + s->num_irqs > ISA_NUM_IRQS) {
                error_setg(errp, "avl-hook: the ISA bus has %d interrupts", ISA_NUM_IRQS);
                return;
            }
            for (uint32_t i = 0; i < s->num_irqs; i++) {
                s->irqs[i] = ISA_BUS(chip)->irqs_in[s->irq_base + i];
            }
        } else if (object_dynamic_cast(chip, TYPE_DEVICE)) {
            /* An interrupt controller: the lines are its inputs */
            for (uint32_t i = 0; i < s->num_irqs; i++) {
                s->irqs[i] = qdev_get_gpio_in(DEVICE(chip), s->irq_base + i);
            }
        } else {
            error_setg(errp, "avl-hook: 'irqchip' %s has no interrupt inputs", s->irqchip);
            return;
        }
    }

    if (!s->file_path) {
        error_setg(errp, "avl-hook: 'file' property required");
        return;
    }

    FILE *f = fopen(s->file_path, "r");
    if (!f) {
        error_setg(errp, "avl-hook: cannot open %s", s->file_path);
        return;
    }

    /*
     * Line 1: Header (Pipe Paths)
     * Format: /tmp/pipe_out,/tmp/pipe_in
     */
    if (fscanf(f, "%255[^,],%255s\n", out_path, in_path) != 2) {
        error_setg(errp, "avl-hook: First line must be OUT_PIPE,IN_PIPE");
        fclose(f);
        return;
    }

    /*
     * Lines 2+: Memory Regions
     * Format: 0xADDR,0xSIZE
     * The whole file is validated before anything is opened or mapped.
     */
    while (fscanf(f, "0x%" SCNx64 ",0x%" SCNx64 "\n", &a, &sz) == 2) {
        if (n >= MAX_REGIONS) {
            error_setg(errp, "avl-hook: %s defines more than %d regions",
                       s->file_path, MAX_REGIONS);
            fclose(f);
            return;
        }
        if (sz == 0) {
            error_setg(errp, "avl-hook: %s line %d: region size is zero",
                       s->file_path, n + 2);
            fclose(f);
            return;
        }
        addr[n] = a;
        size[n] = sz;
        n++;
    }

    /* The loop stops at the first line it cannot parse */
    if (!feof(f)) {
        error_setg(errp, "avl-hook: %s line %d: expected 0xADDR,0xSIZE",
                   s->file_path, n + 2);
        fclose(f);
        return;
    }
    fclose(f);

    if (n == 0) {
        error_setg(errp, "avl-hook: %s defines no regions", s->file_path);
        return;
    }

    /* Open pipes - Note: These will block until Python connects */
    s->out_fd = open(out_path, O_WRONLY);
    s->in_fd = open(in_path, O_RDONLY);

    if (s->out_fd < 0 || s->in_fd < 0) {
        error_setg(errp, "avl-hook: Failed to open pipes: %s, %s", out_path, in_path);
        if (s->out_fd >= 0) {
            close(s->out_fd);
        }
        if (s->in_fd >= 0) {
            close(s->in_fd);
        }
        s->out_fd = -1;
        s->in_fd = -1;
        return;
    }

    for (int i = 0; i < n; i++) {
        AvlRegion *r = &s->regions[i];
        r->base_addr = addr[i];
        r->id = i;
        r->parent = s;

        char mr_name[32];
        snprintf(mr_name, sizeof(mr_name), "avl-mem-%d", r->id);

        memory_region_init_io(&r->mr, OBJECT(s), &avl_ops, r, mr_name, size[i]);
        memory_region_add_subregion_overlap(get_system_memory(), addr[i], &r->mr, 10);
    }
    s->num_regions = n;

    /* AVL holds the event pipe open, so this does not block. The main loop applies the events */
    if (s->event_path) {
        s->event_fd = open(s->event_path, O_RDONLY | O_NONBLOCK);
        if (s->event_fd < 0) {
            error_setg(errp, "avl-hook: Failed to open event pipe: %s", s->event_path);
            return;
        }
        qemu_set_fd_handler(s->event_fd, avl_event_drain, NULL, s);
    }

    s->exit_notifier.notify = avl_exit_notify;
    qemu_add_exit_notifier(&s->exit_notifier);
}

static Property avl_properties[] = {
    DEFINE_PROP_STRING("file", AvlDevice, file_path),
    /* Events: the pipe, the type of the interrupt controller or ISA bus, its first input line and the number of lines */
    DEFINE_PROP_STRING("events", AvlDevice, event_path),
    DEFINE_PROP_STRING("irqchip", AvlDevice, irqchip),
    DEFINE_PROP_UINT32("irq-base", AvlDevice, irq_base, 0),
    DEFINE_PROP_UINT32("num-irqs", AvlDevice, num_irqs, 0),
    DEFINE_PROP_END_OF_LIST(),
};

static void avl_class_init(ObjectClass *klass, void *data) {
    DeviceClass *dc = DEVICE_CLASS(klass);
    dc->realize = avl_realize;
    dc->desc = "AVL memory and interrupt hook";
    /* The regions stay mapped for the life of QEMU */
    dc->hotpluggable = false;
    set_bit(DEVICE_CATEGORY_MISC, dc->categories);
    device_class_set_props(dc, avl_properties);
}

static const TypeInfo avl_info = {
    .name          = TYPE_AVL_DEVICE,
    .parent        = TYPE_DEVICE,
    .instance_size = sizeof(AvlDevice),
    .class_init    = avl_class_init,
};

static void avl_register_types(void) {
    type_register_static(&avl_info);
}

type_init(avl_register_types)
