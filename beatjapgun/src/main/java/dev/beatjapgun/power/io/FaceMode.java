package dev.beatjapgun.power.io;

import com.mojang.serialization.Codec;
import java.util.Locale;
import net.minecraft.util.StringRepresentable;

public enum FaceMode implements StringRepresentable {
    BOTH(0x4FA34A), INPUT(0x3C7DD9), OUTPUT(0xE07B24), FUEL(0xC2412D), OFF(0x888888);

    static final Codec<FaceMode> CODEC = StringRepresentable.fromEnum(FaceMode::values);
    private static final FaceMode[] ORDER = values();
    public final int color;

    FaceMode(int color) { this.color = color; }

    @Override public String getSerializedName() { return name().toLowerCase(Locale.ROOT); }
    public String translationKey() { return "io.beatjapgun." + getSerializedName(); }
    public boolean canInsert() { return this == BOTH || this == INPUT || this == FUEL; }
    public boolean canExtract() { return this == BOTH || this == OUTPUT; }

    FaceMode next(boolean reverse, boolean hasFuel) {
        int step = reverse ? -1 : 1;
        int i = Math.floorMod(ordinal() + step, ORDER.length);
        if (!hasFuel && ORDER[i] == FUEL) i += step;
        return ORDER[i];
    }
}
