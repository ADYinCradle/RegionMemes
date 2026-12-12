package dev.beatjap.battle;

import dev.beatjap.Beatjap;
import dev.beatjap.soldier.FactionSoldier;
import java.util.HashSet;
import java.util.function.IntSupplier;
import net.minecraft.core.BlockPos;
import net.minecraft.core.UUIDUtil;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.tags.TagKey;
import net.minecraft.world.entity.item.PrimedTnt;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.gamerules.GameRules;
import net.minecraft.world.level.pathfinder.Path;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.capabilities.BlockCapability;
import net.neoforged.neoforge.event.EventHooks;
import net.neoforged.neoforge.event.level.ExplosionEvent;
import org.jspecify.annotations.Nullable;

public final class BattleDemolition {
    private static final int RADIUS = 32;
    private static final double PLANT_REACH_SQ = 2.5 * 2.5;
    private static final int FUSE_TICKS = 60;
    public static final TagKey<Block> TARGETS = TagKey.create(Registries.BLOCK,
            Identifier.fromNamespaceAndPath(Beatjap.MOD_ID, "sabotage_targets"));
    // Optional providers report 0 (skip), 1 (machine) or 2 (power infrastructure).
    private static final BlockCapability<IntSupplier, @Nullable Void> PRIORITY = BlockCapability.createVoid(
            Identifier.fromNamespaceAndPath(Beatjap.MOD_ID, "sabotage_priority"), IntSupplier.class);
    private static final BlockCapability<Runnable, @Nullable Void> SABOTAGE = BlockCapability.createVoid(
            Identifier.fromNamespaceAndPath(Beatjap.MOD_ID, "sabotage"), Runnable.class);
    private static final String MACHINE = "beatjap:sabotage_machine";
    private static final String BATTLE = "beatjap:sabotage_battle";

    private BattleDemolition() {}

    public static @Nullable Path findPath(ServerLevel level, FactionSoldier soldier) {
        if (!BuiltInRegistries.BLOCK.getTagOrEmpty(TARGETS).iterator().hasNext() || !canUseTnt(level, soldier)) {
            return null;
        }
        var power = new HashSet<BlockPos>();
        var machines = new HashSet<BlockPos>();
        BlockPos origin = soldier.blockPosition();
        for (int x = (origin.getX() - RADIUS) >> 4; x <= (origin.getX() + RADIUS) >> 4; x++) {
            for (int z = (origin.getZ() - RADIUS) >> 4; z <= (origin.getZ() + RADIUS) >> 4; z++) {
                var chunk = level.getChunkSource().getChunkNow(x, z);
                if (chunk == null) continue;
                for (var pos : chunk.getBlockEntitiesPos()) {
                    if (pos.distToCenterSqr(soldier.position()) > RADIUS * RADIUS) continue;
                    int priority = priority(level, pos, chunk.getBlockState(pos));
                    if (priority == 0 || hasCharge(level, pos)) continue;
                    (priority == 2 ? power : machines).add(pos);
                }
            }
        }
        if (!power.isEmpty()) {
            var preferred = soldier.getNavigation().createPath(power, 1);
            if (preferred != null && preferred.canReach()) return preferred;
        }
        if (machines.isEmpty()) return null;
        var path = soldier.getNavigation().createPath(machines, 1);
        return path != null && path.canReach() ? path : null;
    }

    private static int priority(ServerLevel level, BlockPos pos, BlockState state) {
        if (!state.is(TARGETS) || !level.getWorldBorder().isWithinBounds(pos)) return 0;
        var priority = level.getCapability(PRIORITY, pos, state, null, null);
        return priority == null ? 0 : priority.getAsInt();
    }

    public static boolean isMachine(ServerLevel level, BlockPos pos) {
        return level.isLoaded(pos) && priority(level, pos, level.getBlockState(pos)) > 0;
    }

    public static boolean plant(ServerLevel level, FactionSoldier soldier, BlockPos pos) {
        if (pos.distToCenterSqr(soldier.position()) > PLANT_REACH_SQ || !isMachine(level, pos)) return false;
        var hit = level.clip(new ClipContext(soldier.getEyePosition(), Vec3.atCenterOf(pos),
                ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, soldier));
        if (hit.getType() != HitResult.Type.BLOCK || !hit.getBlockPos().equals(pos)) return false;

        BlockPos chargePos = pos.relative(hit.getDirection());
        if (!level.isLoaded(chargePos) || !level.getBlockState(chargePos).getCollisionShape(level, chargePos).isEmpty()
                || hasCharge(level, pos) || !canUseTnt(level, soldier)) {
            return false;
        }
        Vec3 anchor = Vec3.atBottomCenterOf(chargePos);
        var charge = new PrimedTnt(level, anchor.x, anchor.y, anchor.z, soldier);
        charge.setNoGravity(true);
        charge.setDeltaMovement(Vec3.ZERO);
        charge.setFuse(FUSE_TICKS);
        charge.getPersistentData().putLong(MACHINE, pos.asLong());
        charge.getPersistentData().store(BATTLE, UUIDUtil.CODEC, soldier.getBattleId());
        if (!level.addFreshEntity(charge)) return false;
        level.playSound(null, chargePos, SoundEvents.TNT_PRIMED, SoundSource.BLOCKS, 1.0F, 1.0F);
        return true;
    }

    private static boolean hasCharge(ServerLevel level, BlockPos pos) {
        return !level.getEntitiesOfClass(PrimedTnt.class, new AABB(pos).inflate(2),
                tnt -> tnt.getPersistentData().getLong(MACHINE).orElse(Long.MIN_VALUE) == pos.asLong()).isEmpty();
    }

    private static boolean canUseTnt(ServerLevel level, FactionSoldier soldier) {
        return level.getGameRules().get(GameRules.TNT_EXPLODES) && EventHooks.canEntityGrief(level, soldier);
    }

    static void detonate(ExplosionEvent.Detonate event) {
        if (!(event.getLevel() instanceof ServerLevel level)
                || !(event.getExplosion().getDirectSourceEntity() instanceof PrimedTnt charge)) return;
        var target = charge.getPersistentData().getLong(MACHINE);
        if (target.isEmpty()) return;
        BlockPos pos = BlockPos.of(target.get());
        boolean reached = event.getAffectedBlocks().contains(pos);
        event.getAffectedBlocks().clear();
        event.getAffectedEntities().clear();
        var battleId = charge.getPersistentData().read(BATTLE, UUIDUtil.CODEC).orElse(null);
        if (!reached || !level.dimension().equals(Level.OVERWORLD) || !BattleData.get(level).active.containsKey(battleId)
                || !isMachine(level, pos)) return;
        var owner = event.getExplosion().getIndirectSourceEntity();
        boolean allowed = owner == null ? level.getGameRules().get(GameRules.MOB_GRIEFING)
                : EventHooks.canEntityGrief(level, owner) && EventHooks.onEntityDestroyBlock(owner, pos, level.getBlockState(pos));
        if (allowed) {
            var action = level.getCapability(SABOTAGE, pos, null);
            if (action != null) action.run();
        }
    }
}
