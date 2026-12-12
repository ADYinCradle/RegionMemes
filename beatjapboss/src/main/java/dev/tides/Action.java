package dev.tides;

public enum Action {
    IDLE(0), DODGE(13);

    public final int duration;

    Action(int duration) { this.duration = duration; }
}
