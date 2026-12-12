package dev.beatjapgun.emplaced.client;

import dev.beatjapgun.BeatjapGun;
import dev.beatjapgun.emplaced.EmplacementSeat;
import net.minecraft.client.entity.ClientAvatarEntity;
import net.minecraft.client.model.HumanoidModel.ArmPose;
import net.minecraft.client.renderer.entity.state.AvatarRenderState;
import net.minecraft.world.entity.Avatar;
import net.minecraft.world.entity.HumanoidArm;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.phys.Vec3;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.renderstate.AvatarRenderStateModifier;
import net.neoforged.neoforge.client.renderstate.RegisterRenderStateModifiersEvent;

@EventBusSubscriber(modid = BeatjapGun.MOD_ID, value = Dist.CLIENT)
public final class EmplacementPlayerPose extends AvatarRenderStateModifier {
    private static final double FOOT_CLEARANCE = 2.0 / 16;

    @SubscribeEvent public static void register(RegisterRenderStateModifiersEvent event) {
        event.registerAvatarEntityModifier(new EmplacementPlayerPose());
    }

    @Override public <T extends Avatar & ClientAvatarEntity> void accept(T avatar, AvatarRenderState state) {
        if (!(avatar instanceof Player) || !(avatar.getVehicle() instanceof EmplacementSeat seat)) return;
        state.isPassenger = false;
        state.passengerOffset = Vec3.ZERO.relative(seat.getDirection(), -FOOT_CLEARANCE);
        // Share the turn between shoulders and head without changing world-space gaze.
        state.yRot *= .5F;
        state.bodyRot += state.yRot;
        if (state.leftArmPose == ArmPose.EMPTY && state.rightArmPose == ArmPose.EMPTY) {
            boolean right = state.mainArm == HumanoidArm.RIGHT;
            state.rightArmPose = right ? ArmPose.ITEM : ArmPose.BRUSH;
            state.leftArmPose = right ? ArmPose.BRUSH : ArmPose.ITEM;
        }
    }
}
