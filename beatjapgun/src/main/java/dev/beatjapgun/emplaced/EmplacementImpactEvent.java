package dev.beatjapgun.emplaced;

import net.minecraft.core.BlockPos;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import net.neoforged.bus.api.Event;

// Once per accepted direct trace or uncancelled blast, before damage and terrain changes.
public final class EmplacementImpactEvent extends Event {
    public final Player operator;
    public final BlockPos station;
    public final EmplacementConfig.Kind kind;
    public final Vec3 origin;
    public final HitResult impact;
    public final double radius;

    EmplacementImpactEvent(Player operator, EmplacementBlockEntity station, EmplacementAim aim) {
        this.operator = operator;
        this.station = station.getBlockPos();
        kind = station.kind;
        origin = aim.origin();
        impact = aim.hit();
        radius = kind.indirect() ? EmplacementConfig.RADIUS.get() : 0;
    }
}
