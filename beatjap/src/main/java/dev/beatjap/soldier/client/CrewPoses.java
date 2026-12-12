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
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.phys.Vec2;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.attachment.AttachmentType;
import net.neoforged.neoforge.capabilities.BlockCapability;
import net.neoforged.neoforge.event.entity.EntityLeaveLevelEvent;
import net.neoforged.neoforge.event.tick.EntityTickEvent;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.NeoForgeRegistries;
import org.jspecify.annotations.Nullable;

@EventBusSubscriber(modid = Beatjap.MOD_ID, value = Dist.CLIENT)
public final class CrewPoses {
    private static final DeferredHolder<AttachmentType<?>, AttachmentType<Pair<Boolean, BlockPos>>> DUTY =
            DeferredHolder.create(NeoForgeRegistries.Keys.ATTACHMENT_TYPES, Identifier.parse("beatjapgun:crew_pose"));
    private static final DeferredHolder<AttachmentType<?>, AttachmentType<Pair<Item, Long>>> SUPPLY =
            DeferredHolder.create(NeoForgeRegistries.Keys.ATTACHMENT_TYPES, Identifier.parse("beatjapgun:crew_supply_pose"));
    private static final BlockCapability<Vec2, Float> FACING =
            BlockCapability.create(Identifier.parse("beatjapgun:crew_facing"), Vec2.class, Float.class);
    private static final Map<FactionSoldier, Motion> ACTIVE = new IdentityHashMap<>();

    private static final class Track {
        int previous = LAST, frame = LAST;

        void tick(boolean active) {
            previous = frame;
            frame = Math.clamp(frame + (active ? -1 : 1), 0, LAST);
        }

        float sample(float partialTick) {
            return Mth.lerp(partialTick, previous, frame);
        }
    }

    private static final class Motion {
        BlockPos anchor;
        boolean operator;
        final Track duty = new Track(), offer = new Track(), bow = new Track();
        ItemStack icon = ItemStack.EMPTY;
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

        var supply = duty == null ? null : soldier.getExistingDataOrNull(SUPPLY);
        if (supply == null) motion.icon = ItemStack.EMPTY;
        else if (!motion.icon.is(supply.getFirst())) {
            motion.icon = supply.getFirst().getDefaultInstance();
            // Tracking may begin halfway through a transfer.
            long elapsed = soldier.level().getGameTime() - supply.getSecond();
            motion.offer.frame = Math.min(motion.offer.frame, Math.clamp(LAST - elapsed, 0, LAST));
        }
        motion.duty.tick(duty != null);
        motion.offer.tick(supply != null);
        motion.bow.tick(duty != null && soldier.isAttackPaused());
        if (motion.duty.previous == LAST && duty == null) ACTIVE.remove(soldier);
    }

    record Pose(float guardFrame, float offerFrame, float bowFrame, float pitch, ItemStack icon) {
        boolean showIcon() {
            return !icon.isEmpty() && bowFrame == LAST && CrewPoseLibrary.clips().prop().visibleFrames().contains((int) offerFrame);
        }
    }

    static @Nullable Pose extract(FactionSoldier soldier, FactionSoldierRenderer.State state, float partialTick) {
        var motion = ACTIVE.get(soldier);
        if (motion == null) return null;
        float duty = motion.duty.sample(partialTick);
        float weight = 1 - duty / LAST;
        var look = motion.operator ? soldier.level().getCapability(FACING, motion.anchor, partialTick) : null;
        float yaw = look != null ? look.y : (float) Math.toDegrees(Math.atan2(state.x - motion.anchor.getX() - .5,
                motion.anchor.getZ() + .5 - state.z));
        state.bodyRot = Mth.rotLerp(weight, state.bodyRot, yaw);
        if (!motion.operator) state.yRot *= 1 - weight;
        return new Pose(motion.operator ? duty : LAST, motion.offer.sample(partialTick),
                motion.bow.sample(partialTick), look == null ? 0 : weight * look.x, motion.icon);
    }
}
