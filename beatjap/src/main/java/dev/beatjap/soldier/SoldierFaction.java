package dev.beatjap.soldier;

import java.util.Locale;
import net.minecraft.util.StringRepresentable;

public enum SoldierFaction implements StringRepresentable {
    GUO, GONG, RI, WEI;

    public static final StringRepresentable.EnumCodec<SoldierFaction> CODEC = StringRepresentable.fromEnum(SoldierFaction::values);

    public boolean attacksPlayers() {
        return this == RI || this == WEI;
    }

    public boolean isEnemyOf(SoldierFaction other) {
        return attacksPlayers() != other.attacksPlayers();
    }

    @Override
    public String getSerializedName() {
        return name().toLowerCase(Locale.ROOT);
    }
}
