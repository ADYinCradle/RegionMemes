package dev.beatjap.battle;

import dev.beatjap.Beatjap;
import dev.beatjap.soldier.FactionSoldier;
import java.util.HashSet;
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
import net.minecraft.world.level.gamerules.GameRules;
import net.minecraft.world.level.pathfinder.Path;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.event.EventHooks;
import net.neoforged.neoforge.event.level.ExplosionEvent;
import org.jspecify.annotations.Nullable;

public final class BattleDemolition {
    private static final int RADIUS = 32;
    private static final double PLANT_REACH_SQ = 2.5 * 2.5;
    private static final int FUSE_TICKS = 60;
    private static final TagKey<Block> TARGETS = TagKey.create(Registries.BLOCK,
            Identifier.fromNamespaceAndPath(Beatjap.MOD_ID, "sabotage_targets"));
    private static final String MACHINE = "beatjap:sabotage_machine";
    private static final String BATTLE = "beatjap:sabotage_battle";

    private BattleDemolition() {}

    public static @Nullable Path findPath(ServerLevel level, FactionSoldier soldier) {
        if (!BuiltInRegistries.BLOCK.getTagOrEmpty(TARGETS).iterator().hasNext() || !canUseTnt(level, soldier)) {
            return null;
        }
        var targets = new HashSet<BlockPos>();
        BlockPos origin = soldier.blockPosition();
        for (int x = (origin.getX() - RADIUS) >> 4; x <= (origin.getX() + RADIUS) >> 4; x++) {
            for (int z = (origin.getZ() - RADIUS) >> 4; z <= (origin.getZ() + RADIUS) >> 4; z++) {
                var chunk = level.getChunkSource().getChunkNow(x, z);
                if (chunk == null) continue;
                for (var pos : chunk.getBlockEntitiesPos()) {
                    if (pos.distToCenterSqr(soldier.position()) <= RADIUS * RADIUS && chunk.getBlockState(pos).is(TARGETS)
                            && level.getWorldBorder().isWithinBounds(pos) && !hasCharge(level, pos)) {
                        targets.add(pos);
                    }
                }
            }
        }
        var path = soldier.getNavigation().createPath(targets, 1);
        return path != null && path.canReach() ? path : null;
    }

    public static boolean isMachine(ServerLevel level, BlockPos pos) {
        return level.isLoaded(pos) && level.getWorldBorder().isWithinBounds(pos) && level.getBlockState(pos).is(TARGETS);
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
            // Use regular block drops for the machine, including its block entity loot.
            level.destroyBlock(pos, true, charge);
        }
    }
}
