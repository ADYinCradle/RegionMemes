package dev.beatjapgun.emplaced.suppression;

import dev.beatjapgun.BeatjapGun;
import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.emplaced.EmplacementImpactEvent;
import java.util.HashMap;
import java.util.Map;
import java.util.UUID;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.tags.TagKey;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.OwnableEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.HitResult;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.ModContainer;
import net.neoforged.fml.config.ModConfig;
import net.neoforged.neoforge.attachment.AttachmentType;
import net.neoforged.neoforge.capabilities.EntityCapability;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.common.Tags;
import net.neoforged.neoforge.event.entity.EntityLeaveLevelEvent;
import net.neoforged.neoforge.event.tick.LevelTickEvent;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;
import net.neoforged.neoforge.registries.NeoForgeRegistries;

public final class Suppression {
    private static final TagKey<EntityType<?>> BOSSES = TagKey.create(Registries.ENTITY_TYPE, Armory.id("bosses"));
    private static final TagKey<Item> HELMETS = TagKey.create(Registries.ITEM, Identifier.parse("beatjap:steel_helmets"));
    private static final EntityCapability<UUID, Void> SOLDIER_OWNER =
            EntityCapability.createVoid(Identifier.parse("beatjap:soldier_owner"), UUID.class);
    private static final DeferredRegister<AttachmentType<?>> ATTACHMENTS =
            DeferredRegister.create(NeoForgeRegistries.Keys.ATTACHMENT_TYPES, BeatjapGun.MOD_ID);
    private static final DeferredHolder<AttachmentType<?>, AttachmentType<Suppression>> DATA =
            ATTACHMENTS.register("suppression", () -> AttachmentType.builder(Suppression::new).build());

    private final Map<Integer, SuppressionState> targets = new HashMap<>();
    private long tick;

    private Suppression() {}

    public static void register(IEventBus bus, ModContainer container) {
        container.registerConfig(ModConfig.Type.SYNCED, SuppressionConfig.SPEC, "beatjapgun-suppression-server.toml");
        ATTACHMENTS.register(bus);
        NeoForge.EVENT_BUS.addListener(Suppression::impact);
        NeoForge.EVENT_BUS.addListener(Suppression::finish);
        NeoForge.EVENT_BUS.addListener(Suppression::leave);
        NeoForge.EVENT_BUS.addListener(MobResponse::react);
        NeoForge.EVENT_BUS.addListener(MobResponse::death);
    }

    private static void impact(EmplacementImpactEvent shot) {
        var level = (ServerLevel) shot.operator.level();
        if (shot.kind.machineGun()) sample(level, shot, true, SuppressionConfig.HEAVY.get(), SuppressionConfig.LIGHT.get());
        else sample(level, shot, false, shot.radius, shot.radius + SuppressionConfig.EXTRA.get());
    }

    private static void sample(ServerLevel level, EmplacementImpactEvent shot, boolean burst, double inner, double outer) {
        var end = shot.impact.getLocation();
        double radius = Math.max(inner, outer);
        // Entity queries use strict box overlap. Include bodies exactly on the outer boundary.
        var bounds = new AABB(burst ? shot.origin : end, end).inflate(radius + 1e-7);
        for (var target : level.getEntitiesOfClass(LivingEntity.class, bounds)) {
            var box = target.getBoundingBox();
            var point = burst ? Exposure.closest(box, shot.origin, end) : end;
            double distance = box.distanceToSqr(point);
            if (distance > radius * radius || !eligible(level, shot.operator, target)) continue;
            int grade = distance <= inner * inner ? 2 : 1;
            if (target.getItemBySlot(EquipmentSlot.HEAD).is(HELMETS)) grade--;
            var start = point.equals(end) && shot.impact instanceof BlockHitResult block && block.getType() == HitResult.Type.BLOCK
                    ? point.relative(block.getDirection(), .001) : point;
            if (grade > 0 && Exposure.blocked(level, start, target.getEyePosition(), target)) grade--;
            if (grade > 0 && Exposure.blocked(level, start, box.getCenter(), target)) grade--;
            if (grade == 0) continue;
            var data = level.getData(DATA);
            var state = data.targets.computeIfAbsent(target.getId(), id -> new SuppressionState());
            state.record(data.tick, point, burst, grade == 2);
        }
    }

    private static boolean eligible(ServerLevel level, Player operator, LivingEntity target) {
        if (!target.isAlive() || operator.isAlliedTo(target)
                || target.typeHolder().is(Tags.EntityTypes.BOSSES) || target.typeHolder().is(BOSSES)) return false;
        if (target instanceof Player player) return player.gameMode().isSurvival() && level.isPvpAllowed();
        if (!(target instanceof Mob)) return false;
        UUID owner;
        if (target instanceof OwnableEntity pet) {
            var reference = pet.getOwnerReference();
            owner = reference == null ? null : reference.getUUID();
        } else owner = target.getCapability(SOLDIER_OWNER);
        if (owner == null) return true;
        return level.isPvpAllowed() && !owner.equals(operator.getUUID())
                && !operator.isAlliedTo(level.getPlayerInAnyDimension(owner));
    }

    private static void finish(LevelTickEvent.Post event) {
        if (!(event.getLevel() instanceof ServerLevel level)) return;
        var data = level.getExistingDataOrNull(DATA);
        if (data == null) return;
        data.targets.entrySet().removeIf(entry -> !(level.getEntity(entry.getKey()) instanceof LivingEntity target)
                || !target.isAlive() || entry.getValue().finish(target, data.tick));
        data.tick++;
    }

    private static void leave(EntityLeaveLevelEvent event) {
        if (!(event.getLevel() instanceof ServerLevel level) || !(event.getEntity() instanceof LivingEntity target)) return;
        MobResponse.clear(target);
        var data = level.getExistingDataOrNull(DATA);
        if (data != null) data.targets.remove(target.getId());
    }
}
