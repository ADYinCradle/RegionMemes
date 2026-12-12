package dev.tides.client;

import com.mojang.math.Axis;
import dev.tides.Combat;
import dev.tides.Tides;
import net.minecraft.client.entity.ClientAvatarEntity;
import net.minecraft.client.model.HumanoidModel;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.client.renderer.entity.state.AvatarRenderState;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.core.component.DataComponents;
import net.minecraft.resources.Identifier;
import net.minecraft.util.Mth;
import net.minecraft.util.context.ContextKey;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.Avatar;
import net.minecraft.world.entity.HumanoidArm;
import net.minecraft.world.entity.player.Player;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.RenderHandEvent;
import net.neoforged.neoforge.client.renderstate.AvatarRenderStateModifier;
import net.neoforged.neoforge.client.renderstate.RegisterRenderStateModifiersEvent;
import org.joml.Quaternionf;
import org.joml.Vector3f;

import static dev.tides.Action.DODGE;

/** Snapshot once per avatar. The body, held items and armor all sample the same clock. */
@EventBusSubscriber(modid = Tides.MOD_ID, value = Dist.CLIENT)
public final class DuelPose {
    private static final ContextKey<Frame> POSE = new ContextKey<>(Identifier.fromNamespaceAndPath(Tides.MOD_ID, "pose"));
    private static final float RAD = Mth.DEG_TO_RAD;

    private record Frame(float yaw, float amount, float travel) {}

    private static float ease(float time, float from, float to) {
        float u = Mth.clamp((time - from) / (to - from), 0, 1);
        return u * u * (3 - 2 * u);
    }

    @SubscribeEvent
    public static void snapshots(RegisterRenderStateModifiersEvent event) {
        event.registerAvatarEntityModifier(new AvatarRenderStateModifier() {
            @Override
            public <T extends Avatar & ClientAvatarEntity> void accept(T entity, AvatarRenderState render) {
                if (!(entity instanceof Player player) || !player.isAlive() || render.isSpectator ||
                        render.isFallFlying || render.isPassenger || render.isVisuallySwimming || player.isSleeping()) return;
                Combat.State state = Combat.state(player);
                if (state.action() != DODGE) return;
                float age = state.age(player) + render.partialTick;
                if (age >= DODGE.duration) return;
                float tuck = ease(age, 0, 2.5F) * (1 - ease(age, DODGE.duration - 5, DODGE.duration));
                float spin = ease(age, .35F, DODGE.duration - 2);
                render.setRenderData(POSE, new Frame(state.yaw(), tuck, spin));
            }
        });
    }

    private static void rotate(ModelPart part, float weight, float pitch, float yaw, float roll) {
        part.xRot = Mth.lerp(weight, part.xRot, pitch * RAD);
        part.yRot = Mth.lerp(weight, part.yRot, yaw * RAD);
        part.zRot = Mth.lerp(weight, part.zRot, roll * RAD);
    }

    public static void apply(HumanoidModel<?> model, AvatarRenderState avatar) {
        Frame f = avatar.getRenderData(POSE);
        if (f == null) return;
        float w = f.amount;
        float angle = (f.yaw - avatar.bodyRot) * RAD;
        var spin = new Quaternionf().rotationAxis(f.travel * 2 * Mth.PI, Mth.cos(angle), 0, -Mth.sin(angle));
        // Rotate about the waist in the direction of movement, independently of the camera.
        var pivot = spin.transform(new Vector3f(0, 8, 0));
        model.root().setPos(-pivot.x, 8 + 1.5F * w - pivot.y, -pivot.z);
        model.root().rotateBy(spin);
        rotate(model.head, w, 46, 0, 0);
        model.head.y += 4.7F * w;
        model.head.z -= 4 * w;
        model.body.z -= 4 * w;
        rotate(model.body, w, 32, 0, 0);
        rotate(model.leftArm, w, -93, 26, -9);
        rotate(model.rightArm, w, -110, -29, 9);
        rotate(model.leftLeg, w, -71, 0, -6);
        rotate(model.rightLeg, w, -51, 0, 6);
        model.leftLeg.z += 2.5F * w;
        model.rightLeg.z += 2.5F * w;
    }

    @SubscribeEvent
    public static void hands(RenderHandEvent event) {
        var state = event.getPlayerState();
        var avatar = state.avatarRenderState;
        if (avatar == null) return;
        Frame f = avatar.getRenderData(POSE);
        if (f == null) return;
        boolean main = event.getHand() == InteractionHand.MAIN_HAND;
        boolean shield = event.getItemStack().has(DataComponents.BLOCKS_ATTACKS);
        if ((!main || !event.getItemStack().is(net.minecraft.tags.ItemTags.SWORDS)) && !shield) return;
        var hands = state.firstPersonHandsAndItems;
        var item = main ? hands.mainHandRenderState : hands.offHandRenderState;
        float side = event.getHand().asArm(avatar.mainArm) == HumanoidArm.RIGHT ? 1 : -1;
        var stack = event.getPoseStack();
        event.setCanceled(true);
        stack.pushPose();
        stack.translate(.56F * side, -.52F - .6F * event.getEquipProgress(), -.72F);
        float w = f.amount;
        stack.translate(-side * .11F * w, -.28F * w, -.05F * w);
        stack.rotateDegrees(Axis.ZP, side * 33 * w);
        stack.rotateDegrees(Axis.XP, -37 * w);
        item.submit(stack, event.getSubmitNodeCollector(), event.getPackedLight(), OverlayTexture.NO_OVERLAY, 0);
        stack.popPose();
    }
}
