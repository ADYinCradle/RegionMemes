package dev.beatjap.soldier.client;

import com.mojang.blaze3d.vertex.PoseStack;
import dev.beatjap.Beatjap;
import dev.beatjap.soldier.FactionSoldier;
import java.util.List;
import net.minecraft.client.Minecraft;
import net.minecraft.client.model.HumanoidModel;
import net.minecraft.client.model.geom.ModelLayers;
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.HumanoidMobRenderer;
import net.minecraft.client.renderer.entity.MobRenderer;
import net.minecraft.client.renderer.entity.layers.CustomHeadLayer;
import net.minecraft.client.renderer.entity.layers.WingsLayer;
import net.minecraft.client.renderer.entity.state.HumanoidRenderState;
import net.minecraft.client.renderer.state.level.CameraRenderState;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.world.entity.HumanoidArm;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.ItemStack;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.AddClientReloadListenersEvent;
import net.neoforged.neoforge.client.event.EntityRenderersEvent;
import org.jspecify.annotations.Nullable;

@EventBusSubscriber(modid = Beatjap.MOD_ID, value = Dist.CLIENT)
public final class FactionSoldierRenderer extends MobRenderer<FactionSoldier, FactionSoldierRenderer.State, HumanoidModel<FactionSoldierRenderer.State>> {
    private static final Identifier FALLBACK_TEXTURE =
            Identifier.fromNamespaceAndPath(Beatjap.MOD_ID, "textures/entity/japanese_soldier.png");
    private static final float PLAYER_MODEL_SCALE = 0.9375F;
    private final HumanoidModel<State> wideModel;
    private final HumanoidModel<State> slimModel;

    public FactionSoldierRenderer(EntityRendererProvider.Context context) {
        super(context, new SoldierPoseModel(context.bakeLayer(ModelLayers.PLAYER), false), 0.5F);
        wideModel = model;
        slimModel = new SoldierPoseModel(context.bakeLayer(ModelLayers.PLAYER_SLIM), true);
        addLayer(new CustomHeadLayer<>(this, context.getModelSet(), context.getPlayerSkinRenderCache()));
        addLayer(new WingsLayer<>(this, context.getModelSet(), context.getEquipmentRenderer()));
        addLayer(new SoldierPoseModel.Hands(this));
        addLayer(new SoldierPartsLayer(this));
    }

    @SubscribeEvent
    public static void register(EntityRenderersEvent.RegisterRenderers event) {
        event.registerEntityRenderer(Beatjap.JAPANESE_SOLDIER.get(), FactionSoldierRenderer::new);
        event.registerEntityRenderer(Beatjap.NATIONALIST_SOLDIER.get(), FactionSoldierRenderer::new);
        event.registerEntityRenderer(Beatjap.COMMUNIST_SOLDIER.get(), FactionSoldierRenderer::new);
        event.registerEntityRenderer(Beatjap.PUPPET_SOLDIER.get(), FactionSoldierRenderer::new);
    }

    @SubscribeEvent
    public static void registerParts(AddClientReloadListenersEvent event) {
        event.addListener(Identifier.fromNamespaceAndPath(Beatjap.MOD_ID, "soldier_parts"), SoldierPartModels.INSTANCE);
        event.addListener(Identifier.fromNamespaceAndPath(Beatjap.MOD_ID, "crew_poses"), CrewPoseLibrary.INSTANCE);
    }

    @Override
    public State createRenderState() {
        // The dispatcher routes AvatarRenderState through the player skin renderer.
        return new State();
    }

    @Override
    public void extractRenderState(FactionSoldier soldier, State state, float partialTick) {
        super.extractRenderState(soldier, state, partialTick);
        HumanoidMobRenderer.extractHumanoidRenderState(soldier, state, partialTick, itemModelResolver);
        state.crew = CrewPoses.extract(soldier, state, partialTick);
        if (state.crew == null) {
            state.leftArmPose = armPose(soldier, HumanoidArm.LEFT);
            state.rightArmPose = armPose(soldier, HumanoidArm.RIGHT);
        } else {
            state.leftArmPose = state.rightArmPose = HumanoidModel.ArmPose.EMPTY;
            state.leftHandItemStack = state.rightHandItemStack = ItemStack.EMPTY;
            state.leftHandItemState.clear();
            state.rightHandItemState.clear();
            if (state.crew.showIcon()) {
                var client = Minecraft.getInstance();
                client.getModelManager().getItemModel(CrewPoseLibrary.clips().icon()).update(state.rightHandItemState,
                        ItemStack.EMPTY, itemModelResolver, ItemDisplayContext.NONE, client.level, soldier, soldier.getId());
            }
        }
        var unit = soldier.getUnit();
        state.texture = unit == null ? FALLBACK_TEXTURE : unit.texture();
        state.slim = unit != null && unit.slim();
        state.parts = unit == null ? List.of() : unit.parts();
    }

    private static HumanoidModel.ArmPose armPose(FactionSoldier soldier, HumanoidArm arm) {
        return HumanoidMobRenderer.usesSpearPose(soldier.getItemHeldByArm(arm), arm, soldier)
                ? HumanoidModel.ArmPose.SPEAR : HumanoidModel.ArmPose.EMPTY;
    }

    @Override
    protected boolean shouldShowName(FactionSoldier soldier, double distanceSquared) {
        return (distanceSquared < 256.0 && soldier.getOrderNotice() != null) || super.shouldShowName(soldier, distanceSquared);
    }

    @Override
    protected Component getNameTag(FactionSoldier soldier) {
        var notice = soldier.getOrderNotice();
        return notice == null ? super.getNameTag(soldier) : notice;
    }

    @Override
    public void submit(State state, PoseStack poseStack, SubmitNodeCollector collector, CameraRenderState camera) {
        model = state.slim ? slimModel : wideModel;
        super.submit(state, poseStack, collector, camera);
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
        private boolean slim;
        CrewPoses.@Nullable Pose crew;
        List<Identifier> parts = List.of();
    }
}
