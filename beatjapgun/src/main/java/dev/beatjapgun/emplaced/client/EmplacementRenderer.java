package dev.beatjapgun.emplaced.client;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.QuadInstance;
import com.mojang.math.Axis;
import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.emplaced.EmplacementBlockEntity;
import dev.beatjapgun.emplaced.EmplacementConfig.Kind;
import java.util.EnumMap;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.client.renderer.block.dispatch.BlockStateModelPart;
import net.minecraft.client.renderer.blockentity.BlockEntityRenderer;
import net.minecraft.client.renderer.blockentity.state.BlockEntityRenderState;
import net.minecraft.client.renderer.feature.ModelFeatureRenderer;
import net.minecraft.client.renderer.rendertype.RenderTypes;
import net.minecraft.client.renderer.state.level.CameraRenderState;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.client.renderer.texture.TextureAtlas;
import net.minecraft.core.Direction;
import net.minecraft.world.level.block.HorizontalDirectionalBlock;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.client.event.ModelEvent;
import net.neoforged.neoforge.client.model.standalone.SimpleUnbakedStandaloneModel;
import net.neoforged.neoforge.client.model.standalone.StandaloneModelKey;
import org.jspecify.annotations.Nullable;

public final class EmplacementRenderer implements BlockEntityRenderer<EmplacementBlockEntity, EmplacementRenderer.State> {
    private static final EnumMap<Kind, Rig> RIGS = new EnumMap<>(Kind.class);

    private record Rig(StandaloneModelKey<BlockStateModelPart> base, StandaloneModelKey<BlockStateModelPart> yaw,
                       StandaloneModelKey<BlockStateModelPart> pitch, float y, float z, float dy, float dz) {}

    public static final class State extends BlockEntityRenderState {
        private Rig rig;
        private float base, yaw, pitch, kick;
    }

    static void models(ModelEvent.RegisterStandalone event) {
        for (var kind : Kind.values()) {
            float d = .6F / (float) Math.sqrt(2);
            String path = "block/emplaced/" + kind.id() + "/";
            RIGS.put(kind, new Rig(part(event, path + "base"), part(event, path + "yaw"), part(event, path + "pitch"),
                    kind.indirect() ? 2.48F : 14.5F, kind.indirect() ? 13.5F : 10.15F, kind.indirect() ? -d : 0,
                    kind.indirect() ? d : kind == Kind.MAXIM_TYPE24 ? .8F : .65F));
        }
    }

    private static StandaloneModelKey<BlockStateModelPart> part(ModelEvent.RegisterStandalone event, String path) {
        var key = new StandaloneModelKey<BlockStateModelPart>(() -> path);
        event.register(key, SimpleUnbakedStandaloneModel.simpleModelWrapper(Armory.id(path)));
        return key;
    }

    @Override public State createRenderState() { return new State(); }

    @Override public AABB getRenderBoundingBox(EmplacementBlockEntity station) {
        return new AABB(station.getBlockPos()).inflate(1.5);
    }

    @Override public void extractRenderState(EmplacementBlockEntity station, State state, float partialTick,
            Vec3 camera, ModelFeatureRenderer.@Nullable CrumblingOverlay breaking) {
        BlockEntityRenderer.super.extractRenderState(station, state, partialTick, camera, breaking);
        state.rig = RIGS.get(station.kind);
        float facing = station.getBlockState().getValue(HorizontalDirectionalBlock.FACING).toYRot();
        state.base = 180 - facing;
        var rider = station.operator();
        state.yaw = rider == null ? 0 : facing - rider.getYRot(partialTick);
        state.pitch = rider == null ? 0 : station.kind.indirect()
                ? Math.clamp(rider.getXRot(partialTick) * .5F, -30, 40) : -rider.getXRot(partialTick);
        float age = station.getLevel().getGameTime() - station.lastShot() + partialTick;
        state.kick = Math.clamp(1 - age / Math.min(5, station.kind.interval()), 0, 1);
    }

    @Override public void submit(State state, PoseStack poses, SubmitNodeCollector submits, CameraRenderState camera) {
        var rig = state.rig;
        poses.pushPose();
        poses.translate(.5, 0, .5);
        poses.rotateDegrees(Axis.YP, state.base);
        poses.translate(-.5, 0, -.5);
        draw(poses, submits, rig.base, state.lightCoords);
        poses.translate(.5, rig.y / 16, rig.z / 16);
        poses.rotateDegrees(Axis.YP, state.yaw);
        poses.pushPose();
        poses.translate(-.5, -rig.y / 16, -rig.z / 16);
        draw(poses, submits, rig.yaw, state.lightCoords);
        poses.popPose();
        poses.rotateDegrees(Axis.XP, state.pitch);
        poses.translate(-.5, (state.kick * rig.dy - rig.y) / 16, (state.kick * rig.dz - rig.z) / 16);
        draw(poses, submits, rig.pitch, state.lightCoords);
        poses.popPose();
    }

    private static void draw(PoseStack poses, SubmitNodeCollector submits, StandaloneModelKey<BlockStateModelPart> key, int light) {
        var part = Minecraft.getInstance().getModelManager().getStandaloneModel(key);
        submits.submitCustomGeometry(poses, RenderTypes.entityCutout(TextureAtlas.LOCATION_BLOCKS), (pose, vertices) -> {
            var tint = new QuadInstance();
            tint.setColor(-1);
            tint.setLightCoords(light);
            tint.setOverlayCoords(OverlayTexture.NO_OVERLAY);
            for (var quad : part.getQuads(null)) vertices.putBakedQuad(pose, quad, tint);
            for (var face : Direction.values())
                for (var quad : part.getQuads(face)) vertices.putBakedQuad(pose, quad, tint);
        });
    }
}
