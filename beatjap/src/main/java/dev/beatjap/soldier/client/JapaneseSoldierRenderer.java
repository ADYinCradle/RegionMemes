package dev.beatjap.soldier.client;

import com.mojang.blaze3d.vertex.PoseStack;
import dev.beatjap.Beatjap;
import dev.beatjap.soldier.JapaneseSoldier;
import net.minecraft.client.model.HumanoidModel;
import net.minecraft.client.model.geom.ModelLayers;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.HumanoidMobRenderer;
import net.minecraft.client.renderer.entity.state.HumanoidRenderState;
import net.minecraft.resources.Identifier;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.EntityRenderersEvent;

@EventBusSubscriber(modid = Beatjap.MOD_ID, value = Dist.CLIENT)
public final class JapaneseSoldierRenderer extends HumanoidMobRenderer<JapaneseSoldier, HumanoidRenderState, HumanoidModel<HumanoidRenderState>> {
    private static final Identifier TEXTURE =
            Identifier.fromNamespaceAndPath(Beatjap.MOD_ID, "textures/entity/japanese_soldier.png");
    private static final float PLAYER_MODEL_SCALE = 0.9375F;

    public JapaneseSoldierRenderer(EntityRendererProvider.Context context) {
        this(context, false);
    }

    private JapaneseSoldierRenderer(EntityRendererProvider.Context context, boolean gasMask) {
        super(context, new HumanoidModel<>(context.bakeLayer(ModelLayers.PLAYER)), 0.5F);
        if (gasMask) {
            this.addLayer(new GasMaskLayer(this, context.bakeLayer(GasMaskLayer.MODEL_LAYER)));
        }
    }

    @SubscribeEvent
    public static void register(EntityRenderersEvent.RegisterRenderers event) {
        event.registerEntityRenderer(Beatjap.JAPANESE_SOLDIER.get(), JapaneseSoldierRenderer::new);
        event.registerEntityRenderer(Beatjap.JAPANESE_GAS_SOLDIER.get(), context -> new JapaneseSoldierRenderer(context, true));
    }

    @SubscribeEvent
    public static void registerLayerDefinitions(EntityRenderersEvent.RegisterLayerDefinitions event) {
        event.registerLayerDefinition(GasMaskLayer.MODEL_LAYER, GasMaskLayer::createLayer);
    }

    @Override
    public HumanoidRenderState createRenderState() {
        // The dispatcher routes AvatarRenderState through the player skin renderer.
        return new HumanoidRenderState();
    }

    @Override
    public Identifier getTextureLocation(HumanoidRenderState state) {
        return TEXTURE;
    }

    @Override
    protected void scale(HumanoidRenderState state, PoseStack poseStack) {
        poseStack.scale(PLAYER_MODEL_SCALE, PLAYER_MODEL_SCALE, PLAYER_MODEL_SCALE);
    }
}
