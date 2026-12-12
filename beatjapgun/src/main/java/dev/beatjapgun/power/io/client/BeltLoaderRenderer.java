package dev.beatjapgun.power.io.client;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import dev.beatjapgun.BeatjapGun;
import dev.beatjapgun.power.io.BeltLoaderBlock;
import dev.beatjapgun.power.io.BeltLoaderBlockEntity;
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.client.renderer.blockentity.BlockEntityRenderer;
import net.minecraft.client.renderer.blockentity.state.BlockEntityRenderState;
import net.minecraft.client.renderer.feature.ModelFeatureRenderer;
import net.minecraft.client.renderer.item.ItemModelResolver;
import net.minecraft.client.renderer.item.ItemStackRenderState;
import net.minecraft.client.renderer.state.level.CameraRenderState;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.core.Direction;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.phys.Vec3;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.EntityRenderersEvent;
import org.jspecify.annotations.Nullable;

@EventBusSubscriber(modid = BeatjapGun.MOD_ID, value = Dist.CLIENT)
public final class BeltLoaderRenderer implements BlockEntityRenderer<BeltLoaderBlockEntity, BeltLoaderRenderer.State> {
    private final ItemModelResolver items;

    public static final class State extends BlockEntityRenderState {
        private final ItemStackRenderState icon = new ItemStackRenderState();
        private Direction facing;
    }

    private BeltLoaderRenderer(ItemModelResolver items) { this.items = items; }

    @SubscribeEvent public static void register(EntityRenderersEvent.RegisterRenderers event) {
        event.registerBlockEntityRenderer(BeltLoaderBlock.ENTITY.get(), context -> new BeltLoaderRenderer(context.itemModelResolver()));
    }

    @Override public State createRenderState() { return new State(); }

    @Override public void extractRenderState(BeltLoaderBlockEntity loader, State state, float partialTick,
            Vec3 camera, ModelFeatureRenderer.@Nullable CrumblingOverlay breaking) {
        BlockEntityRenderer.super.extractRenderState(loader, state, partialTick, camera, breaking);
        state.facing = loader.getBlockState().getValue(BeltLoaderBlock.FACING);
        items.updateForTopItem(state.icon, loader.sample(), ItemDisplayContext.GUI, loader.getLevel(), null, 0);
    }

    @Override public void submit(State state, PoseStack poses, SubmitNodeCollector submits, CameraRenderState camera) {
        if (state.icon.isEmpty()) return;
        poses.pushPose();
        poses.translate(.5, .5, .5);
        if (state.facing.getAxis() == Direction.Axis.Y) {
            poses.rotateDegrees(Axis.XP, state.facing == Direction.UP ? 90 : -90);
            poses.rotateDegrees(Axis.YP, 180);
        } else {
            poses.rotateDegrees(Axis.YP, -state.facing.toYRot());
        }
        // Center the GUI silhouette inside the 4x4 inset, just above its surface.
        poses.translate(0, 5 / 16.0, .507);
        submitIcon(state.icon, .24, poses, submits, state.lightCoords);
        poses.popPose();
    }

    static void submitIcon(ItemStackRenderState icon, double width, PoseStack poses, SubmitNodeCollector submits, int light) {
        var bounds = icon.getModelBoundingBox();
        float size = (float) (width / Math.max(1, Math.max(bounds.getXsize(), bounds.getYsize())));
        poses.scale(size, size, (float) (.01 / Math.max(1, bounds.getZsize())));
        poses.translate(bounds.getCenter().scale(-1));
        icon.submit(poses, submits, light, OverlayTexture.NO_OVERLAY, 0);
    }
}
