package dev.beatjapgun.emplaced.suppression;

import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.event.entity.living.LivingEvent;

// One resolved result per target and server tick, including heavy refreshes during cooldown.
public final class SuppressionEvent extends LivingEvent {
    public final Vec3 source;
    public final boolean heavy;
    public final boolean nauseaApplied;

    SuppressionEvent(LivingEntity target, Vec3 source, boolean heavy, boolean nauseaApplied) {
        super(target);
        this.source = source;
        this.heavy = heavy;
        this.nauseaApplied = nauseaApplied;
    }
}
