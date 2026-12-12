package dev.beatjapgun.emplaced;

import com.mojang.datafixers.util.Pair;
import dev.beatjapgun.armory.Armory;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.OwnableEntity;
import net.minecraft.world.entity.ai.targeting.TargetingConditions;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.EntityHitResult;
import net.neoforged.neoforge.attachment.AttachmentType;
import net.neoforged.neoforge.capabilities.EntityCapability;
import net.neoforged.neoforge.event.tick.LevelTickEvent;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.NeoForgeRegistries;
import org.jspecify.annotations.Nullable;

record EmplacementActor(LivingEntity operator, @Nullable Player credit) {
    private static final DeferredHolder<AttachmentType<?>, AttachmentType<Map<Mob, EmplacementCrew>>> ORDERS =
            DeferredHolder.create(NeoForgeRegistries.Keys.ATTACHMENT_TYPES, Armory.id("crew_orders"));
    private static final EntityCapability<UUID, Void> OWNER =
            EntityCapability.createVoid(Identifier.parse("beatjap:soldier_owner"), UUID.class);
    private static final EntityCapability<Pair, TargetingConditions.Selector> TARGET =
            EntityCapability.create(Identifier.parse("beatjap:crew_target"), Pair.class, TargetingConditions.Selector.class);

    // Runs after crew validation. A hit can release other orders during this pass.
    static void tick(LevelTickEvent.Post event) {
        if (!(event.getLevel() instanceof ServerLevel level)) return;
        var orders = level.getExistingDataOrNull(ORDERS);
        if (orders == null || orders.isEmpty()) return;
        for (var order : List.copyOf(orders.values())) {
            if (!order.onDuty() || order.role() != EmplacementCrew.Role.OPERATOR || !order.soldier().isAlive()
                    || !level.isPositionEntityTicking(order.post())) continue;
            var station = (EmplacementBlockEntity) level.getBlockEntity(order.anchor());
            if (!station.canFire()) continue;
            var actor = new EmplacementActor(order.soldier(), order.owner());
            @SuppressWarnings("unchecked")
            Pair<LivingEntity, Integer> action = order.soldier().getCapability(TARGET, (target, world) -> !actor.friendly(world, target));
            if (action != null) station.fire(level, actor, action.getFirst(), action.getSecond());
        }
    }

    boolean friendly(ServerLevel level, LivingEntity target) {
        if (operator.isAlliedTo(target)) return true;
        if (credit == null) return false;
        if (operator != credit && credit.isAlliedTo(target)) return true;
        if (target instanceof Player) return !level.isPvpAllowed();
        UUID owner;
        if (target instanceof OwnableEntity pet) {
            var reference = pet.getOwnerReference();
            owner = reference == null ? null : reference.getUUID();
        } else owner = target.getCapability(OWNER);
        return owner != null && (!level.isPvpAllowed() || owner.equals(credit.getUUID())
                || credit.isAlliedTo(level.getPlayerInAnyDimension(owner)));
    }

    boolean clear(ServerLevel level, EmplacementAim aim, double radius) {
        if (radius == 0) return !(aim.hit() instanceof EntityHitResult hit && hit.getEntity() instanceof LivingEntity target
                && friendly(level, target));
        var center = aim.hit().getLocation();
        var bounds = new AABB(center, center).inflate(radius + 1e-7);
        // The guard radius can be smaller than the effect. Only other allies hold the order.
        for (var target : level.getEntitiesOfClass(LivingEntity.class, bounds))
            if (target != operator && target.isAlive() && target.getBoundingBox().distanceToSqr(center) <= radius * radius
                    && friendly(level, target)) return false;
        return true;
    }
}
