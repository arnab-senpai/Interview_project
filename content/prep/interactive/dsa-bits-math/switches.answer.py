def matches(tags, want, ban):
    both = tags & want
    bad = tags & ban
    return both == want and bad == 0


def change(tags, on, off):
    return (tags | on) & ~off
