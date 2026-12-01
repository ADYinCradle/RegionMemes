package dev.beatjap.soldier;

import dev.beatjap.Beatjap;
import java.util.Locale;
import net.minecraft.util.StringRepresentable;
import net.minecraft.world.entity.EntityType;

public enum SoldierFaction implements StringRepresentable {
    GUO, GONG, RI, WEI;

    public static final StringRepresentable.EnumCodec<SoldierFaction> CODEC = StringRepresentable.fromEnum(SoldierFaction::values);

    public boolean attacksPlayers() {
        return this == RI || this == WEI;
    }

    public boolean isEnemyOf(SoldierFaction other) {
        return attacksPlayers() != other.attacksPlayers();
    }

    public EntityType<FactionSoldier> soldierType() {
        return switch (this) {
            case GUO -> Beatjap.NATIONALIST_SOLDIER.get();
            case GONG -> Beatjap.COMMUNIST_SOLDIER.get();
            case RI -> Beatjap.JAPANESE_SOLDIER.get();
            case WEI -> Beatjap.PUPPET_SOLDIER.get();
        };
    }

    @Override
    public String getSerializedName() {
        return name().toLowerCase(Locale.ROOT);
    }
}
