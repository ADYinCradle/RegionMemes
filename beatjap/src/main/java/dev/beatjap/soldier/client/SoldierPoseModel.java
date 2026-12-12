package dev.beatjap.soldier.client;

import static dev.beatjap.soldier.client.CrewPoseLibrary.LAST;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import dev.beatjap.soldier.client.FactionSoldierRenderer.State;
import net.minecraft.client.model.HumanoidModel;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.client.renderer.entity.layers.ItemInHandLayer;
import net.minecraft.client.renderer.entity.state.HumanoidRenderState;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.HumanoidArm;

final class SoldierPoseModel extends HumanoidModel<State> {
    private final ModelPart[] bones = {head, body, rightArm, leftArm, rightLeg, leftLeg};
    private final boolean slim;

    SoldierPoseModel(ModelPart root, boolean slim) {
        super(root);
        this.slim = slim;
    }

    @Override
    public void setupAnim(State state) {
        super.setupAnim(state);
        var pose = state.crew;
        if (pose == null) return;
        var clips = CrewPoseLibrary.clips();
        if (pose.guardFrame() < LAST) {
            apply(clips.guard(), pose.guardFrame(), state.isCrouching);
            head.xRot += pose.pitch() * Mth.DEG_TO_RAD;
        }
        if (pose.offerFrame() < LAST) apply(clips.offer(), pose.offerFrame(), state.isCrouching);
        if (pose.bowFrame() < LAST) apply(clips.bow(), pose.bowFrame(), false);
    }

    private void apply(CrewPoseLibrary.Clip clip, float frame, boolean crouching) {
        int index = (int) frame;
        float partial = frame - index;
        var frames = clip.frames();
        float t = frame / LAST;
        // F08 is neutral. Restore live motion (or guard) relative to that reference.
        float restore = t * t * (3 - 2 * t);
        for (int i = 0; i < bones.length; i++) {
            var bone = bones[i];
            // Keep the vanilla crouch and its shoulder height under the arm animation.
            if (crouching && bone != rightArm && bone != leftArm) continue;
            var a = frames[index][i];
            var b = frames[Math.min(index + 1, LAST)][i];
            var idle = frames[LAST][i];
            bone.setPos(Mth.lerp(partial, a[0], b[0]) + restore * (bone.x - idle[0]),
                    crouching ? bone.y : Mth.lerp(partial, a[1], b[1]) + restore * (bone.y - idle[1]),
                    Mth.lerp(partial, a[2], b[2]) + restore * (bone.z - idle[2]));
            bone.setRotation(Mth.lerp(partial, a[3], b[3]) + restore * (bone.xRot - idle[3]),
                    Mth.lerp(partial, a[4], b[4]) + restore * (bone.yRot - idle[4]),
                    Mth.lerp(partial, a[5], b[5]) + restore * (bone.zRot - idle[5]));
        }
    }

    @Override
    public void translateToHand(HumanoidRenderState state, HumanoidArm arm, PoseStack poses) {
        root().translateAndRotate(poses);
        if (slim) poses.translate((arm == HumanoidArm.RIGHT ? .5F : -.5F) / 16, 0, 0);
        getArm(arm).translateAndRotate(poses);
    }

    static final class Hands extends ItemInHandLayer<State, HumanoidModel<State>> {
        Hands(FactionSoldierRenderer renderer) {
            super(renderer);
        }

        @Override
        public void submit(PoseStack poses, SubmitNodeCollector collector, int light, State state, float yRot, float xRot) {
            if (state.crew == null) {
                super.submit(poses, collector, light, state, yRot, xRot);
                return;
            }
            if (state.isInvisible || state.rightHandItemState.isEmpty()) return;
            var clips = CrewPoseLibrary.clips();
            var prop = clips.prop();
            var offset = prop.offset();
            var rotation = prop.rotationDeg();
            var model = getParentModel();
            poses.pushPose();
            model.root().translateAndRotate(poses);
            model.getArm(clips.mount()).translateAndRotate(poses);
            poses.translate(offset[0] / 16, offset[1] / 16, offset[2] / 16);
            poses.rotateDegrees(Axis.ZP, rotation[2]);
            poses.rotateDegrees(Axis.YP, rotation[1]);
            poses.rotateDegrees(Axis.XP, rotation[0] + 180);
            float scale = prop.unitsPerTexel();
            poses.scale(scale, scale, scale);
            poses.translate((8 - prop.anchorUV()[0]) / 16, (prop.anchorUV()[1] - 8) / 16, 0);
            state.rightHandItemState.submit(poses, collector, light, OverlayTexture.NO_OVERLAY, state.outlineColor);
            poses.popPose();
        }
    }
}
