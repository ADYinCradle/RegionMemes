package dev.beatjap.soldier.client;

import com.mojang.blaze3d.vertex.PoseStack;
import java.util.List;
import net.minecraft.client.model.HumanoidModel;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.client.renderer.entity.LivingEntityRenderer;
import net.minecraft.client.renderer.entity.layers.RenderLayer;
import net.minecraft.client.renderer.rendertype.RenderType;
import net.minecraft.client.renderer.rendertype.RenderTypes;

final class SoldierPartsLayer extends RenderLayer<FactionSoldierRenderer.State, HumanoidModel<FactionSoldierRenderer.State>> {
    SoldierPartsLayer(FactionSoldierRenderer renderer) {
        super(renderer);
    }

    @Override
    public void submit(PoseStack poses, SubmitNodeCollector collector, int light, FactionSoldierRenderer.State state,
            float yRot, float xRot) {
        if (state.isInvisible || state.parts.isEmpty()) return;
        var model = getParentModel();
        int overlay = LivingEntityRenderer.getOverlayCoords(state, 0);
        for (var id : state.parts) {
            var part = SoldierPartModels.INSTANCE.get(id);
            if (part == null) continue;
            var renderType = RenderTypes.entityCutoutCull(part.texture());
            for (var attachment : part.attachments()) {
                var mount = switch (attachment.mount()) {
                    case HEAD -> model.head;
                    case BODY -> model.body;
                    case RIGHT_ARM -> model.rightArm;
                    case LEFT_ARM -> model.leftArm;
                    case RIGHT_LEG -> model.rightLeg;
                    case LEFT_LEG -> model.leftLeg;
                };
                submitMount(poses, collector, light, overlay, model, mount, renderType, attachment.quads());
            }
        }
    }

    static void submitMount(PoseStack poses, SubmitNodeCollector collector, int light, int overlay,
            HumanoidModel<?> model, ModelPart mount, RenderType renderType, List<ModelPart.Polygon> quads) {
        if (!mount.visible) return;
        poses.pushPose();
        model.root().translateAndRotate(poses);
        mount.translateAndRotate(poses);
        // Capture the animated mount pose now. Vertices convert model units to blocks (1/16).
        collector.submitCustomGeometry(poses, renderType, (pose, consumer) -> {
            for (var quad : quads) {
                for (var vertex : quad.vertices()) {
                    consumer.addVertex(pose, vertex.worldX(), vertex.worldY(), vertex.worldZ())
                            .setColor(-1).setUv(vertex.u(), vertex.v()).setOverlay(overlay).setLight(light)
                            .setNormal(pose, quad.normal());
                }
            }
        });
        poses.popPose();
    }
}
