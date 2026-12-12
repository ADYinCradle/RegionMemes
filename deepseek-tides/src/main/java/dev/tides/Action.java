package dev.tides;

/** One clock drives hit testing, buffered follow-ups and first/third person poses. */
public enum Action {
    IDLE(0, 0, 0), LIGHT1(5, 14, 13), LIGHT2(5, 14, 13), LIGHT3(7, 19, 17),
    CHARGE(0, 22, 0), HEAVY(10, 24, 24), CHARGED(9, 26, 32),
    DASH(5, 16, 18), ROLL_CUT(4, 15, 13), COUNTER(5, 17, 15),
    DODGE(0, 13, 24), BREAK(0, 20, 0);

    public final int hit, duration, cost;

    Action(int hit, int duration, int cost) {
        this.hit = hit;
        this.duration = duration;
        this.cost = cost;
    }
}
