package dev.beatjap.soldier;

import java.util.Locale;
import net.minecraft.util.StringRepresentable;

public enum SoldierTier implements StringRepresentable {
    PRIVATE, SQUAD, COMPANY, DIVISION;

    public static final StringRepresentable.EnumCodec<SoldierTier> CODEC = StringRepresentable.fromEnum(SoldierTier::values);

    @Override
    public String getSerializedName() {
        return name().toLowerCase(Locale.ROOT);
    }
}
