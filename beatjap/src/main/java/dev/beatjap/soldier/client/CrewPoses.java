package dev.beatjap.soldier.client;

import static dev.beatjap.soldier.client.CrewPoseLibrary.LAST;

import com.mojang.datafixers.util.Pair;
import dev.beatjap.Beatjap;
import dev.beatjap.soldier.FactionSoldier;
import java.util.IdentityHashMap;
import java.util.Map;
import net.minecraft.core.BlockPos;
import net.minecraft.resources.Identifier;
import net.minecraft.util.Mth;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.attachment.AttachmentType;
import net.neoforged.neoforge.event.entity.EntityLeaveLevelEvent;
import net.neoforged.neoforge.event.tick.EntityTickEvent;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.NeoForgeRegistries;
import org.jspecify.annotations.Nullable;

@EventBusSubscriber(modid = Beatjap.MOD_ID, value = Dist.CLIENT)
public final class CrewPoses {
    public enum Action { BOW, OFFER }

    private static final DeferredHolder<AttachmentType<?>, AttachmentType<Pair<Boolean, BlockPos>>> DUTY =
            DeferredHolder.create(NeoForgeRegistries.Keys.ATTACHMENT_TYPES, Identifier.parse("beatjapgun:crew_pose"));
    private static final Map<FactionSoldier, Motion> ACTIVE = new IdentityHashMap<>();

    private static final class Motion {
        BlockPos anchor;
        boolean operator;
        int previous, progress;
        boolean onDuty;
        @Nullable Action action;
        int start, release;
    }

    /** Client thread, once per action. Enter in reverse, hold F00, then return to the current base pose. */
    public static void play(FactionSoldier soldier, Action action, int holdTicks) {
        var motion = ACTIVE.get(soldier);
        if (motion == null || !motion.onDuty) return;
        motion.action = action;
        motion.start = soldier.tickCount;
        motion.release = motion.start + LAST + holdTicks;
    }

    @SubscribeEvent
    public static void leave(EntityLeaveLevelEvent event) {
        if (event.getLevel().isClientSide() && event.getEntity() instanceof FactionSoldier soldier) ACTIVE.remove(soldier);
    }

    @SubscribeEvent
    public static void tick(EntityTickEvent.Post event) {
        if (!(event.getEntity() instanceof FactionSoldier soldier) || !soldier.level().isClientSide() || !DUTY.isBound()) return;
        var duty = soldier.getExistingDataOrNull(DUTY);
        var motion = duty == null ? ACTIVE.get(soldier) : ACTIVE.computeIfAbsent(soldier, key -> new Motion());
        if (motion == null) return;
        if (duty != null) {
            motion.anchor = duty.getSecond();
            motion.operator = duty.getFirst();
        }

        motion.onDuty = duty != null;
        motion.previous = motion.progress;
        motion.progress = Math.clamp(motion.progress + (duty == null ? -1 : 1), 0, LAST);
        if (motion.action != null) {
            if (duty == null && soldier.tickCount < motion.release)
                motion.release = soldier.tickCount - Math.max(0, LAST - (soldier.tickCount - motion.start));
            if (soldier.tickCount >= motion.release + LAST) motion.action = null;
        }
        if (motion.previous == 0 && duty == null) ACTIVE.remove(soldier);
    }

    record Pose(float guardFrame, @Nullable Action action, float actionFrame) {
        boolean showIcon() {
            return action == Action.OFFER && CrewPoseLibrary.clips().prop().visibleFrames().contains((int) actionFrame);
        }
    }

    static @Nullable Pose extract(FactionSoldier soldier, FactionSoldierRenderer.State state, float partialTick) {
        var motion = ACTIVE.get(soldier);
        if (motion == null) return null;
        float weight = Mth.lerp(partialTick, motion.previous, motion.progress);
        float yaw = (float) Math.toDegrees(Math.atan2(state.x - motion.anchor.getX() - .5,
                motion.anchor.getZ() + .5 - state.z));
        state.bodyRot = Mth.rotLerp(weight / LAST, state.bodyRot, yaw);
        if (!motion.operator) state.yRot *= 1 - weight / LAST;
        float frame = motion.action == null ? LAST : Math.max(0, Math.max(LAST - (soldier.tickCount - motion.start + partialTick),
                soldier.tickCount - motion.release + partialTick));
        return new Pose(motion.operator ? LAST - weight : LAST, motion.action, frame);
    }
}
