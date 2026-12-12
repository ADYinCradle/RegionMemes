package dev.tides;

/** Tick zero is the tell. The renderer and the server share this clock. */
public enum Move {
    IDLE(0, 0),
    SHIFT(0, 24),
    SWEEP(12, 37, 23),
    LUNGE(16, 39),
    CRUSH(22, 46),
    VOLLEY(15, 52, 26, 37),
    DIVE(26, 53),
    WINGS(16, 44, 29),
    GRAVITY(26, 54, 39),
    ECHO(14, 49, 32),
    RIFT(20, 47, 32),
    FAN(18, 39),
    RAIN(23, 46);

    private static final Move[] ALL = values();
    public final int hit;
    public final int duration;
    public final int second;
    public final int third;

    Move(int hit, int duration, int... followUps) {
        this.hit = hit;
        this.duration = duration;
        this.second = followUps.length >= 1 ? followUps[0] : -1;
        this.third = followUps.length >= 2 ? followUps[1] : -1;
    }

    static Move read(int id) {
        return id >= 0 && id < ALL.length ? ALL[id] : IDLE;
    }

    public boolean ranged() {
        return this == VOLLEY || this == FAN || this == RIFT || this == RAIN;
    }

    public float radius() {
        return switch (this) {
            case SWEEP -> 6.4F;
            case ECHO -> 7.2F;
            case WINGS -> 7.8F;
            case CRUSH -> 6.5F;
            case GRAVITY -> 7.5F;
            case DIVE -> 4.8F;
            case RIFT -> 3.1F;
            case RAIN -> 2.7F;
            default -> 0;
        };
    }

    public float halfAngle() {
        return switch (this) {
            case WINGS -> 104;
            case SWEEP, ECHO -> 116;
            default -> 180;
        };
    }

    public float wingOffset(boolean second) {
        return this == WINGS ? (second ? 55 : -55) : 0;
    }
}
