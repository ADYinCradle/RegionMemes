package dev.beatjapgun.emplaced;

import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import net.neoforged.bus.api.Event;
import org.jspecify.annotations.Nullable;

// Once per accepted direct trace or uncancelled blast, before damage and terrain changes.
public final class EmplacementImpactEvent extends Event {
    private final EmplacementActor actor;
    public final LivingEntity operator;
    public final BlockPos station;
    public final EmplacementConfig.Kind kind;
    public final Vec3 origin;
    public final HitResult impact;
    public final double radius;

    public @Nullable Player credit() { return actor.credit(); }
    public boolean friendly(LivingEntity target) { return actor.friendly((ServerLevel) operator.level(), target); }

    EmplacementImpactEvent(EmplacementActor actor, EmplacementBlockEntity station, EmplacementAim aim) {
        this.actor = actor;
        operator = actor.operator();
        this.station = station.getBlockPos();
        kind = station.kind;
        origin = aim.origin();
        impact = aim.hit();
        radius = kind.radius();
    }
}
