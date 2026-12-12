package dev.beatjapgun.emplaced.client;

import com.mojang.blaze3d.vertex.PoseStack;
import dev.beatjapgun.emplaced.EmplacementBlockEntity;
import dev.beatjapgun.emplaced.EmplacementRig;
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.client.renderer.blockentity.BlockEntityRenderer;
import net.minecraft.client.renderer.blockentity.state.BlockEntityRenderState;
import net.minecraft.client.renderer.feature.ModelFeatureRenderer;
import net.minecraft.client.renderer.state.level.CameraRenderState;
import net.minecraft.util.Mth;
import net.minecraft.world.level.block.HorizontalDirectionalBlock;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import org.jspecify.annotations.Nullable;

public final class EmplacementRenderer implements BlockEntityRenderer<EmplacementBlockEntity, EmplacementRenderer.State> {
    public static final class State extends BlockEntityRenderState {
        private EmplacementModel.Pose pose;
        public EmplacementModel.Pose pose() { return pose; }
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
        float yaw, pitch;
        if (rider != null) {
            CrewFacing.clear(station);
            yaw = facing.toYRot() - rider.getYRot(partialTick);
            pitch = EmplacementRig.pitch(station.kind, rider.getXRot(partialTick));
        } else {
            var look = CrewFacing.sample(station, partialTick);
            yaw = Mth.wrapDegrees(facing.toYRot() - look.y);
            pitch = EmplacementRig.pitch(station.kind, look.x);
        }
        float age = station.getLevel().getGameTime() - station.lastShot() + partialTick;
        var model = EmplacementModel.of(station.kind, station.itemModel());
        state.pose = model.pose(facing, yaw, pitch, station.rounds() > 0, age, station.kind.interval());
    }

    @Override public void submit(State state, PoseStack poses, SubmitNodeCollector submits, CameraRenderState camera) {
        state.pose.submit(poses, submits, state.lightCoords, -1);
    }
}
