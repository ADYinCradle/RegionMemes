package dev.beatjap.skill;

import java.util.Locale;
import net.minecraft.util.StringRepresentable;

public enum Skill implements StringRepresentable {
    HEALTH(4, true),
    RESISTANCE(10, true),
    GUN_DAMAGE(20, false),
    MELEE_DAMAGE(3, false),
    RELOAD(15, false),
    STEADINESS(20, false),
    SUPPRESSION(25, false),
    SPEED(15, true);

    public static final int LIMIT = 4;
    static final EnumCodec<Skill> CODEC = StringRepresentable.fromEnum(Skill::values);
    private final int perPoint;
    public final boolean active;

    Skill(int perPoint, boolean active) {
        this.perPoint = perPoint;
        this.active = active;
    }

    public int bonus(int points) {
        return this == SUPPRESSION ? Math.min(95, points * perPoint) : points * perPoint;
    }

    public static int spreadReduction(int points) {
        return points * 15;
    }

    @Override public String getSerializedName() { return name().toLowerCase(Locale.ROOT); }
}
