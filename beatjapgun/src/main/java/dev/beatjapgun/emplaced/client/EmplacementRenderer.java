package dev.beatjapgun.emplaced.client;

import com.mojang.blaze3d.vertex.PoseStack;
import dev.beatjapgun.emplaced.EmplacementBlockEntity;
import java.util.WeakHashMap;
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.client.renderer.blockentity.BlockEntityRenderer;
import net.minecraft.client.renderer.blockentity.state.BlockEntityRenderState;
import net.minecraft.client.renderer.feature.ModelFeatureRenderer;
import net.minecraft.client.renderer.state.level.CameraRenderState;
import net.minecraft.core.component.DataComponents;
import net.minecraft.world.level.block.HorizontalDirectionalBlock;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import org.jspecify.annotations.Nullable;

public final class EmplacementRenderer implements BlockEntityRenderer<EmplacementBlockEntity, EmplacementRenderer.State> {
    private record Skin(long tick, EmplacementModel model) {}
    private final WeakHashMap<EmplacementBlockEntity, Skin> skins = new WeakHashMap<>();

    public static final class State extends BlockEntityRenderState {
        private EmplacementModel.Pose pose;
    }

    private EmplacementModel model(EmplacementBlockEntity station, long tick) {
        String id = station.kind.id();
        if (!EmplacementModel.INFANTRY.equals(id)) return EmplacementModel.of(id, null);
        // The equipment snapshot can arrive after the initial block update.
        var skin = skins.get(station);
        if (skin == null || tick - skin.tick >= 5) {
            skin = new Skin(tick, EmplacementModel.of(id, station.equipment().get(DataComponents.ITEM_MODEL)));
            skins.put(station, skin);
        }
        return skin.model;
    }

    @Override public State createRenderState() { return new State(); }

    @Override public AABB getRenderBoundingBox(EmplacementBlockEntity station) {
        return new AABB(station.getBlockPos()).inflate(1.5);
    }

    @Override public void extractRenderState(EmplacementBlockEntity station, State state, float partialTick,
            Vec3 camera, ModelFeatureRenderer.@Nullable CrumblingOverlay breaking) {
        BlockEntityRenderer.super.extractRenderState(station, state, partialTick, camera, breaking);
        var facing = station.getBlockState().getValue(HorizontalDirectionalBlock.FACING);
        var rider = station.operator();
        float yaw = rider == null ? 0 : facing.toYRot() - rider.getYRot(partialTick);
        float pitch = rider == null ? 0 : station.kind.indirect()
                ? Math.clamp(rider.getXRot(partialTick) * .5F, -30, 40) : -rider.getXRot(partialTick);
        long tick = station.getLevel().getGameTime();
        float age = tick - station.lastShot() + partialTick;
        state.pose = model(station, tick).pose(facing, yaw, pitch, station.rounds() > 0, age, station.kind.interval());
    }

    @Override public void submit(State state, PoseStack poses, SubmitNodeCollector submits, CameraRenderState camera) {
        state.pose.submit(poses, submits, state.lightCoords, -1);
    }
}
