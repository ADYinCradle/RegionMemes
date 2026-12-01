package dev.beatjap.soldier.client;

import com.mojang.blaze3d.vertex.PoseStack;
import dev.beatjap.Beatjap;
import dev.beatjap.soldier.FactionSoldier;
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
public final class FactionSoldierRenderer extends HumanoidMobRenderer<FactionSoldier, FactionSoldierRenderer.State, HumanoidModel<FactionSoldierRenderer.State>> {
    private static final Identifier FALLBACK_TEXTURE =
            Identifier.fromNamespaceAndPath(Beatjap.MOD_ID, "textures/entity/japanese_soldier.png");
    private static final float PLAYER_MODEL_SCALE = 0.9375F;

    public FactionSoldierRenderer(EntityRendererProvider.Context context) {
        super(context, new HumanoidModel<>(context.bakeLayer(ModelLayers.PLAYER)), 0.5F);
    }

    @SubscribeEvent
    public static void register(EntityRenderersEvent.RegisterRenderers event) {
        event.registerEntityRenderer(Beatjap.JAPANESE_SOLDIER.get(), FactionSoldierRenderer::new);
        event.registerEntityRenderer(Beatjap.NATIONALIST_SOLDIER.get(), FactionSoldierRenderer::new);
        event.registerEntityRenderer(Beatjap.COMMUNIST_SOLDIER.get(), FactionSoldierRenderer::new);
        event.registerEntityRenderer(Beatjap.PUPPET_SOLDIER.get(), FactionSoldierRenderer::new);
    }

    @Override
    public State createRenderState() {
        // The dispatcher routes AvatarRenderState through the player skin renderer.
        return new State();
    }

    @Override
    public void extractRenderState(FactionSoldier soldier, State state, float partialTick) {
        super.extractRenderState(soldier, state, partialTick);
        var unit = soldier.getUnit();
        state.texture = unit == null ? FALLBACK_TEXTURE : unit.texture();
    }

    @Override
    public Identifier getTextureLocation(State state) {
        return state.texture;
    }

    @Override
    protected void scale(State state, PoseStack poseStack) {
        poseStack.scale(PLAYER_MODEL_SCALE, PLAYER_MODEL_SCALE, PLAYER_MODEL_SCALE);
    }

    public static final class State extends HumanoidRenderState {
        private Identifier texture = FALLBACK_TEXTURE;
    }
}
