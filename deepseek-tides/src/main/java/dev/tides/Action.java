package dev.tides;

/** One clock drives hit testing, buffered follow-ups and first/third person poses. */
public enum Action {
    IDLE(0, 0), LIGHT1(5, 14), LIGHT2(5, 14), LIGHT3(7, 19),
    CHARGE(0, 22), HEAVY(10, 24), CHARGED(9, 26),
    DASH(5, 16), ROLL_CUT(4, 15), COUNTER(5, 17), DODGE(0, 13);

    public final int hit, duration;

    Action(int hit, int duration) {
        this.hit = hit;
        this.duration = duration;
    }
}
