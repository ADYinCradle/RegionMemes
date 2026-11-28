package dev.beatjap.soldier.client;

import com.mojang.blaze3d.vertex.PoseStack;
import dev.beatjap.Beatjap;
import net.minecraft.client.model.EntityModel;
import net.minecraft.client.model.HumanoidModel;
import net.minecraft.client.model.geom.ModelLayerLocation;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.client.model.geom.PartPose;
import net.minecraft.client.model.geom.builders.CubeListBuilder;
import net.minecraft.client.model.geom.builders.LayerDefinition;
import net.minecraft.client.model.geom.builders.MeshDefinition;
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.client.renderer.entity.RenderLayerParent;
import net.minecraft.client.renderer.entity.layers.RenderLayer;
import net.minecraft.client.renderer.entity.state.HumanoidRenderState;
import net.minecraft.resources.Identifier;
import net.minecraft.util.Mth;

final class GasMaskLayer extends RenderLayer<HumanoidRenderState, HumanoidModel<HumanoidRenderState>> {
    static final ModelLayerLocation MODEL_LAYER = new ModelLayerLocation(
            Identifier.fromNamespaceAndPath(Beatjap.MOD_ID, "japanese_gas_soldier"), "gas_mask");
    private static final Identifier TEXTURE = Identifier.fromNamespaceAndPath(Beatjap.MOD_ID, "textures/entity/gas_mask.png");

    private final GasMaskModel mask;

    GasMaskLayer(RenderLayerParent<HumanoidRenderState, HumanoidModel<HumanoidRenderState>> renderer, ModelPart root) {
        super(renderer);
        this.mask = new GasMaskModel(root);
    }

    static LayerDefinition createLayer() {
        var mesh = new MeshDefinition();
        mesh.getRoot().addOrReplaceChild("head", CubeListBuilder.create()
                .texOffs(0, 0).addBox(-3.5F, -6.5F, -5.75F, 7.0F, 5.0F, 2.0F)
                .texOffs(18, 0).addBox(-1.5F, -4.5F, -7.0F, 3.0F, 3.0F, 2.0F), PartPose.ZERO);
        return LayerDefinition.create(mesh, 32, 8);
    }

    @Override
    public void submit(PoseStack poseStack, SubmitNodeCollector collector, int light, HumanoidRenderState state,
            float yRot, float xRot) {
        coloredCutoutModelCopyLayerRender(this.mask, TEXTURE, poseStack, collector, light, state, -1, 1);
    }

    private static final class GasMaskModel extends EntityModel<HumanoidRenderState> {
        private final ModelPart head;

        private GasMaskModel(ModelPart root) {
            super(root);
            this.head = root.getChild("head");
        }

        @Override
        public void setupAnim(HumanoidRenderState state) {
            super.setupAnim(state);
            this.head.yRot = state.yRot * Mth.DEG_TO_RAD;
            this.head.xRot = state.xRot * Mth.DEG_TO_RAD;
        }
    }
}
