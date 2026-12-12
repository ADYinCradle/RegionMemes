package dev.beatjapgun.power.client;

import com.mojang.blaze3d.vertex.PoseStack;
import dev.beatjapgun.BeatjapGun;
import dev.beatjapgun.power.WirePostBlock;
import dev.beatjapgun.power.WirePostBlockEntity;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.client.renderer.blockentity.BlockEntityRenderer;
import net.minecraft.client.renderer.blockentity.state.BlockEntityRenderState;
import net.minecraft.client.renderer.feature.ModelFeatureRenderer;
import net.minecraft.client.renderer.rendertype.RenderTypes;
import net.minecraft.client.renderer.state.level.CameraRenderState;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.EntityRenderersEvent;
import org.jspecify.annotations.Nullable;

@EventBusSubscriber(modid = BeatjapGun.MOD_ID, value = Dist.CLIENT)
public final class WirePostRenderer implements BlockEntityRenderer<WirePostBlockEntity, WirePostRenderer.State> {
    private static final int SEGMENTS = 24, COLOR = 0xFF8A5A2B;

    public static final class State extends BlockEntityRenderState {
        private Vec3 start = Vec3.ZERO;
        private final List<Vec3> ends = new ArrayList<>();
    }

    @SubscribeEvent public static void register(EntityRenderersEvent.RegisterRenderers event) {
        event.registerBlockEntityRenderer(WirePostBlock.ENTITY.get(), context -> new WirePostRenderer());
    }

    @Override public State createRenderState() { return new State(); }
    @Override public boolean shouldRenderOffScreen() { return true; }

    @Override public AABB getRenderBoundingBox(WirePostBlockEntity post) {
        var bounds = new AABB(post.getBlockPos());
        for (var other : post.links()) bounds = bounds.minmax(new AABB(other));
        return bounds.inflate(.04, 1.1, .04);
    }

    @Override public void extractRenderState(WirePostBlockEntity post, State state, float partialTick,
            Vec3 camera, ModelFeatureRenderer.@Nullable CrumblingOverlay breaking) {
        BlockEntityRenderer.super.extractRenderState(post, state, partialTick, camera, breaking);
        state.ends.clear();
        var level = post.getLevel();
        if (level == null) return;
        var pos = post.getBlockPos();
        state.start = WirePostBlock.wireAnchor(post.getBlockState());
        for (var other : post.links()) {
            if (pos.compareTo(other) >= 0 || !level.hasChunkAt(other)) continue;
            var target = level.getBlockState(other);
            if (target.is(WirePostBlock.BLOCK.get())) {
                state.ends.add(Vec3.atLowerCornerOf(other.subtract(pos)).add(WirePostBlock.wireAnchor(target)));
            }
        }
    }

    @Override public void submit(State state, PoseStack poses, SubmitNodeCollector submits, CameraRenderState camera) {
        if (state.ends.isEmpty()) return;
        var start = state.start;
        var ends = List.copyOf(state.ends);
        submits.submitCustomGeometry(poses, RenderTypes.lines(), (pose, vertices) -> {
            for (var end : ends) {
                double sag = start.distanceTo(end) / 16;
                var last = start;
                for (int segment = 1; segment <= SEGMENTS; segment++) {
                    double t = segment / (double) SEGMENTS;
                    var next = start.lerp(end, t).subtract(0, 4 * sag * t * (1 - t), 0);
                    var direction = next.subtract(last).normalize();
                    vertices.addVertex(pose, (float) last.x, (float) last.y, (float) last.z).setColor(COLOR)
                            .setNormal(pose, (float) direction.x, (float) direction.y, (float) direction.z).setLineWidth(1);
                    vertices.addVertex(pose, (float) next.x, (float) next.y, (float) next.z).setColor(COLOR)
                            .setNormal(pose, (float) direction.x, (float) direction.y, (float) direction.z).setLineWidth(1);
                    last = next;
                }
            }
        });
    }
}
