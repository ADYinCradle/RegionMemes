package dev.tides.client;

import com.mojang.math.Axis;
import dev.tides.Action;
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

import static dev.tides.Action.*;

/** Snapshot once per avatar. The body, held items and armor all sample the same clock. */
@EventBusSubscriber(modid = Tides.MOD_ID, value = Dist.CLIENT)
public final class DuelPose {
    private static final ContextKey<Frame> POSE = new ContextKey<>(Identifier.fromNamespaceAndPath(Tides.MOD_ID, "pose"));
    private static final float RAD = Mth.DEG_TO_RAD;

    // Degrees in the right-handed stance. Mirroring includes the winding of the torso.
    private record Cut(float fromPitch, float fromYaw, float toPitch, float toYaw, float wind,
                       float follow, float lean, float advance) {}
    private static final Cut CROSS = new Cut(-123, 68, -57, -67, 38, -44, 14, 23);
    private static final Cut RETURN = new Cut(-65, -68, -121, 64, -41, 37, 11, 26);
    private static final Cut FINISH = new Cut(-159, 21, -45, -32, 31, -41, 25, 35);
    private static final Cut HIGH = new Cut(-173, 42, -46, -38, 48, -51, 32, 37);
    private static final Cut THRUST = new Cut(-38, 45, -90, -8, 45, -29, 24, 39);
    private static final Cut RIPOSTE = new Cut(-143, -35, -73, 52, -28, 37, 19, 32);
    private static final Cut RISING = new Cut(-44, 77, -135, -51, 47, -49, 13, 31);

    private record Frame(Action action, float age, float yaw, float amount, float travel, float beat, Cut cut) {}

    private static float ease(float time, float from, float to) {
        float u = Mth.clamp((time - from) / (to - from), 0, 1);
        return u * u * (3 - 2 * u);
    }

    private static Frame motion(Action action, float age, float yaw) {
        Cut cut = switch (action) {
            case LIGHT2 -> RETURN;
            case LIGHT3 -> FINISH;
            case CHARGE, HEAVY, CHARGED -> HIGH;
            case DASH -> THRUST;
            case ROLL_CUT -> RISING;
            case COUNTER -> RIPOSTE;
            default -> CROSS;
        };
        if (action == DODGE || action == BREAK) {
            float amount = ease(age, 0, 2.5F) * (1 - ease(age, action.duration - 5, action.duration));
            return new Frame(action, age, yaw, amount, ease(age, .35F, action.duration - 2), 0, cut);
        }
        if (action == CHARGE) return new Frame(action, age, yaw, ease(age, 0, 8), 0, 0, cut);
        float width = cut == HIGH || cut == FINISH ? 3 : 2;
        float travel = ease(age, action.hit - width, action.hit + width);
        float pose = action == CHARGED ? 1 : ease(age, 0, action.hit - width);
        float weight = pose * (1 - ease(age, action.hit + width, action.duration));
        return new Frame(action, age, yaw, weight, travel, Mth.sin(travel * Mth.PI), cut);
    }

    @SubscribeEvent
    public static void snapshots(RegisterRenderStateModifiersEvent event) {
        event.registerAvatarEntityModifier(new AvatarRenderStateModifier() {
            @Override
            public <T extends Avatar & ClientAvatarEntity> void accept(T entity, AvatarRenderState render) {
                if (!(entity instanceof Player player) || !player.isAlive() || render.isSpectator ||
                        render.isFallFlying || render.isPassenger || render.isVisuallySwimming || player.isSleeping()) return;
                Combat.State state = Combat.state(player);
                Action action = state.action();
                if (action == IDLE || (action != DODGE && action != BREAK && !Combat.isSword(player))) return;
                float age = state.age(player) + render.partialTick;
                if (age >= action.duration) return;
                Frame f = motion(action, age, state.yaw());
                render.setRenderData(POSE, f);
                if (action.hit > 0 || action == CHARGE) {
                    float turn = Mth.wrapDegrees(f.yaw - render.bodyRot) * f.amount;
                    render.bodyRot += turn;
                    render.yRot = Mth.wrapDegrees(render.yRot - turn) * (1 - f.amount);
                }
            }
        });
    }

    public static void apply(HumanoidModel<?> model, AvatarRenderState avatar) {
        Frame f = avatar.getRenderData(POSE);
        if (f == null) return;
        if (f.action == DODGE) {
            roll(model, avatar, f);
            return;
        }
        float w = f.amount;
        if (f.action == BREAK) {
            float recoil = 1 - ease(f.age, 2, 10);
            rotate(model.body, w, 20 - 49 * recoil, 0, -5);
            rotate(model.head, w, 30 - 56 * recoil, 0, 6);
            rotate(model.leftArm, w, -16 - 82 * recoil, -38, -33);
            rotate(model.rightArm, w, -12 - 37 * recoil, 34, 31);
            model.root().y += 1.2F * w;
            return;
        }
        Cut c = f.cut;
        float u = f.travel;
        float side = avatar.mainArm == HumanoidArm.RIGHT ? 1 : -1;
        var blade = model.getArm(avatar.mainArm);
        var guard = model.getArm(avatar.mainArm.getOpposite());
        boolean reverse = c == RETURN || c == RIPOSTE;
        float weightShift = ease(f.age, f.action.hit - 2, f.action.hit + 1);
        if (f.action == CHARGE) weightShift = 0;
        float twist = side * Mth.lerp(u, c.wind, c.follow);
        float lean = Mth.lerp(weightShift, c == RISING ? 24 : -6, c.lean);
        float dip = (c == RISING ? 2.4F * (1 - u) : .5F) + 1.5F * weightShift;
        rotate(model.body, w, lean, twist, side * (4 - 8 * u));
        // Keep the neck and both shoulders attached while the hips turn underneath.
        float neck = -11 * Mth.sin(lean * RAD);
        model.body.z += w * neck;
        model.head.z += w * neck;
        model.head.xRot -= .12F * w * (1 - 2 * u);
        model.root().y += w * dip;
        float x = 5 * Mth.cos(twist * RAD), z = 5 * Mth.sin(twist * RAD);
        model.rightArm.x = Mth.lerp(w, model.rightArm.x, -x);
        model.leftArm.x = Mth.lerp(w, model.leftArm.x, x);
        model.rightArm.z = Mth.lerp(w, model.rightArm.z, neck + z);
        model.leftArm.z = Mth.lerp(w, model.leftArm.z, neck - z);
        float pitch = Mth.lerp(u, c.fromPitch, c.toPitch);
        float yaw = Mth.lerp(u, c.fromYaw, c.toYaw);
        if (c == THRUST) {
            pitch = Mth.lerp(weightShift, c.fromPitch, c.toPitch);
            yaw = Mth.lerp(weightShift, c.fromYaw, c.toYaw);
        }
        rotate(blade, w, pitch, side * yaw, side * (reverse ? -1 : 1) * (13 - 26 * u));
        boolean shield = avatar.getUseItemStackForArm(avatar.mainArm.getOpposite()).has(DataComponents.BLOCKS_ATTACKS);
        rotate(guard, w, shield ? -72 + 23 * u : -41 + 66 * u, -side * (shield ? 15 : 31), -side * 17);
        var front = (side > 0) != reverse ? model.rightLeg : model.leftLeg;
        var back = front == model.rightLeg ? model.leftLeg : model.rightLeg;
        float step = Mth.lerp(weightShift, -10, c.advance);
        rotate(front, w, -step, 0, 0);
        rotate(back, w, step * .82F, 0, 0);
        front.y -= w * f.beat * 1.8F;
    }

    private static void rotate(ModelPart part, float weight, float pitch, float yaw, float roll) {
        part.xRot = Mth.lerp(weight, part.xRot, pitch * RAD);
        part.yRot = Mth.lerp(weight, part.yRot, yaw * RAD);
        part.zRot = Mth.lerp(weight, part.zRot, roll * RAD);
    }

    private static void roll(HumanoidModel<?> model, AvatarRenderState avatar, Frame f) {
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
        if (f.action == DODGE || f.action == BREAK) {
            stack.translate(-side * .11F * w, -.28F * w, -.05F * w);
            stack.rotateDegrees(Axis.ZP, side * 33 * w);
            stack.rotateDegrees(Axis.XP, -37 * w);
        } else if (shield) {
            stack.translate(-side * .14F * w, (.08F - .21F * f.travel) * w, -.09F * w);
            stack.rotateDegrees(Axis.YP, side * 24 * w);
        } else {
            Cut c = f.cut;
            float across = Mth.lerp(f.travel, c.fromYaw, c.toYaw) / 70;
            float height = (-Mth.lerp(f.travel, c.fromPitch, c.toPitch) - 85) / 90;
            float thrust = c == THRUST ? ease(f.age, f.action.hit - 2, f.action.hit) : f.beat;
            if (c == THRUST) across = 1 - thrust;
            stack.translate(side * w * (-.26F + .31F * across), w * (.10F + .28F * height),
                    w * (.05F - .21F * thrust));
            stack.rotateDegrees(Axis.YP, side * w * (12 - 27 * across));
            stack.rotateDegrees(Axis.ZP, side * w * (13 - 45 * across));
            stack.rotateDegrees(Axis.XP, w * (38 * height - (c == THRUST ? 78 : 54) * thrust));
        }
        item.submit(stack, event.getSubmitNodeCollector(), event.getPackedLight(), OverlayTexture.NO_OVERLAY, 0);
        stack.popPose();
    }
}
