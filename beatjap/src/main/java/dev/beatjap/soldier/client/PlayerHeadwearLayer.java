package dev.beatjap.soldier.client;

import com.mojang.blaze3d.vertex.PoseStack;
import dev.beatjap.Beatjap;
import net.minecraft.client.model.player.PlayerModel;
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.client.renderer.entity.RenderLayerParent;
import net.minecraft.client.renderer.entity.layers.RenderLayer;
import net.minecraft.client.renderer.entity.state.AvatarRenderState;
import net.minecraft.client.renderer.rendertype.RenderTypes;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.core.component.DataComponents;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.EntityRenderersEvent;

@EventBusSubscriber(modid = Beatjap.MOD_ID, value = Dist.CLIENT)
public final class PlayerHeadwearLayer extends RenderLayer<AvatarRenderState, PlayerModel> {
    private PlayerHeadwearLayer(RenderLayerParent<AvatarRenderState, PlayerModel> renderer) {
        super(renderer);
    }

    @SubscribeEvent
    public static void register(EntityRenderersEvent.AddLayers event) {
        for (var skin : event.getSkins()) {
            var renderer = event.getPlayerRenderer(skin);
            renderer.addLayer(new PlayerHeadwearLayer(renderer));
        }
    }

    @Override
    public void submit(PoseStack poses, SubmitNodeCollector collector, int light, AvatarRenderState state,
            float yRot, float xRot) {
        if (state.headEquipment.isEmpty()) return;
        var asset = state.headEquipment.get(DataComponents.EQUIPPABLE).assetId().orElseThrow();
        var part = SoldierPartModels.INSTANCE.headwear(asset.identifier());
        if (part == null) return;
        var model = getParentModel();
        SoldierPartsLayer.submitMount(poses, collector, light, OverlayTexture.NO_OVERLAY, model, model.head,
                RenderTypes.entityCutoutCull(part.texture()), part.playerHead());
    }
}
