package dev.beatjapgun.power.io.client.view;

import com.mojang.blaze3d.platform.Lighting;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import com.mojang.math.Axis;
import dev.beatjapgun.BeatjapGun;
import dev.beatjapgun.power.io.FaceMode;
import dev.beatjapgun.power.io.client.view.MachineIoView.Flow;
import dev.beatjapgun.power.io.client.view.MachineIoView.Neighbor;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.function.Function;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.navigation.ScreenRectangle;
import net.minecraft.client.gui.render.pip.PictureInPictureRenderer;
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.client.renderer.block.BlockModelRenderState;
import net.minecraft.client.renderer.block.model.BlockDisplayContext;
import net.minecraft.client.renderer.rendertype.RenderTypes;
import net.minecraft.client.renderer.state.gui.pip.PictureInPictureRenderState;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.client.renderer.texture.TextureAtlasSprite;
import net.minecraft.core.Direction;
import net.minecraft.data.AtlasIds;
import net.minecraft.resources.Identifier;
import net.minecraft.util.LightCoordsUtil;
import net.minecraft.world.level.block.state.BlockState;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.RegisterPictureInPictureRenderersEvent;
import org.joml.Matrix3x2f;
import org.joml.Matrix3x2fc;
import org.joml.Quaternionfc;
import org.joml.Vector3f;
import org.jspecify.annotations.Nullable;

@EventBusSubscriber(modid = BeatjapGun.MOD_ID, value = Dist.CLIENT)
public final class MachineIoRenderer extends PictureInPictureRenderer<MachineIoRenderer.State> {
    private static final BlockDisplayContext DISPLAY = BlockDisplayContext.create();
    private record Face(Direction side, FaceMode mode, TextureAtlasSprite icon, boolean selected) {}
    private record Adjacent(Vector3f normal, BlockModelRenderState model, Flow flow) {}

    record State(int x0, int y0, float scale, Matrix3x2fc pose, @Nullable ScreenRectangle scissorArea,
                 Quaternionfc rotation, BlockModelRenderState machine, List<Face> faces, List<Adjacent> neighbors)
            implements PictureInPictureRenderState {
        @Override public int x1() { return x0 + MachineIoView.SIZE; }
        @Override public int y1() { return y0 + MachineIoView.SIZE; }
        @Override public @Nullable ScreenRectangle bounds() {
            return PictureInPictureRenderState.getBounds(x0, y0, x1(), y1(), pose, scissorArea);
        }
    }

    @SubscribeEvent public static void register(RegisterPictureInPictureRenderersEvent event) {
        event.register(State.class, MachineIoRenderer::new);
    }

    @Override public Class<State> getRenderStateClass() { return State.class; }
    @Override protected String getTextureLabel() { return "machine IO"; }
    @Override protected float getTranslateY(int height, int guiScale) { return height * .5F; }

    static void extract(GuiGraphicsExtractor g, int x, int y, Quaternionfc rotation, float scale, BlockState machine,
            Function<Direction, FaceMode> modes, Map<Direction, Neighbor> neighbors, @Nullable Direction selected) {
        var faces = new ArrayList<Face>(3);
        var adjacent = new ArrayList<Adjacent>(neighbors.size());
        var gui = Minecraft.getInstance().getAtlasManager().getAtlasOrThrow(AtlasIds.GUI);
        for (var side : Direction.values()) {
            var normal = rotation.transform(side.step());
            var neighbor = neighbors.get(side);
            if (neighbor != null) adjacent.add(new Adjacent(normal, model(neighbor.state()), neighbor.flow()));
            if (normal.z <= 0) continue;
            var mode = modes.apply(side);
            var id = Identifier.fromNamespaceAndPath(BeatjapGun.MOD_ID, "container/industrial_io/face_" + mode.getSerializedName());
            faces.add(new Face(side, mode, gui.getSprite(id), side == selected));
        }
        g.submitPictureInPictureRenderState(new State(x, y, scale, new Matrix3x2f(g.pose()), g.peekScissorStack(),
                rotation, model(machine), faces, adjacent));
    }

    private static BlockModelRenderState model(BlockState state) {
        var model = new BlockModelRenderState();
        Minecraft.getInstance().getBlockModelResolver().update(model, state, DISPLAY);
        return model;
    }

    @Override protected void renderToTexture(State state, PoseStack poses, SubmitNodeCollector submits) {
        Minecraft.getInstance().gameRenderer.lighting().setupFor(Lighting.Entry.ITEMS_3D);
        // PiP starts with Y down and Z reversed. Work in camera space with +Z toward the viewer.
        poses.rotateDegrees(Axis.XP, 180);
        for (var neighbor : state.neighbors) {
            var n = neighbor.normal;
            poses.pushPose();
            // Keep the selectable cube in front even when looking straight along a connection.
            poses.translate(n.x * MachineIoView.DISTANCE, n.y * MachineIoView.DISTANCE, n.z * MachineIoView.DISTANCE - 3);
            poses.rotate(state.rotation);
            poses.scale(.45F, .45F, .45F);
            block(poses, submits, neighbor.model);
            poses.popPose();
            flow(poses, submits, neighbor);
        }
        poses.rotate(state.rotation);
        block(poses, submits, state.machine);
        for (var face : state.faces) face(poses, submits, face);
    }

    private static void block(PoseStack poses, SubmitNodeCollector submits, BlockModelRenderState model) {
        poses.pushPose();
        poses.translate(-.5F, -.5F, -.5F);
        model.submit(poses, submits, LightCoordsUtil.FULL_BRIGHT, OverlayTexture.NO_OVERLAY, 0);
        poses.popPose();
    }

    private static void face(PoseStack poses, SubmitNodeCollector submits, Face face) {
        poses.pushPose();
        switch (face.side) {
            case UP -> poses.rotateDegrees(Axis.XP, -90);
            case DOWN -> poses.rotateDegrees(Axis.XP, 90);
            default -> poses.rotateDegrees(Axis.YP, -face.side.toYRot());
        }
        poses.translate(0, 0, .502F);
        submits.order(1).submitCustomGeometry(poses, RenderTypes.debugQuads(), (pose, v) -> {
            // Keep the translucent fill off the border regardless of quad sorting.
            float edge = face.selected ? .455F : .5F;
            if (face.mode != FaceMode.OFF)
                rect(pose, v, -edge, -edge, edge, edge, (face.selected ? 0x90000000 : 0x68000000) | face.mode.color);
            if (face.selected) {
                rect(pose, v, -.5F, -.5F, .5F, -edge, -1);
                rect(pose, v, -.5F, edge, .5F, .5F, -1);
                rect(pose, v, -.5F, -edge, -edge, edge, -1);
                rect(pose, v, edge, -edge, .5F, edge, -1);
            }
        });
        submits.order(2).submitCustomGeometry(poses, RenderTypes.text(face.icon.atlasLocation()), (pose, vertices) -> {
            var v = face.icon.wrap(vertices);
            icon(pose, v, .03F, -.035F, .002F, 0xBF101513);
            icon(pose, v, 0, 0, .004F, -1);
        });
        poses.popPose();
    }

    private static void icon(PoseStack.Pose pose, VertexConsumer v, float x, float y, float z, int color) {
        float r = .31F;
        v.addVertex(pose, x - r, y + r, z).setColor(color).setUv(0, 0).setLight(LightCoordsUtil.FULL_BRIGHT);
        v.addVertex(pose, x - r, y - r, z).setColor(color).setUv(0, 1).setLight(LightCoordsUtil.FULL_BRIGHT);
        v.addVertex(pose, x + r, y - r, z).setColor(color).setUv(1, 1).setLight(LightCoordsUtil.FULL_BRIGHT);
        v.addVertex(pose, x + r, y + r, z).setColor(color).setUv(1, 0).setLight(LightCoordsUtil.FULL_BRIGHT);
    }

    private static void flow(PoseStack poses, SubmitNodeCollector submits, Adjacent neighbor) {
        var n = neighbor.normal;
        float length = (float) Math.hypot(n.x, n.y);
        // End-on connections project inside the machine. Don't stamp a marker over its face icon.
        if (neighbor.flow == Flow.NONE || length < MachineIoView.MIN_PROJECTION) return;
        poses.pushPose();
        float distance = MachineIoView.markerDistance(length);
        poses.translate(n.x * distance, n.y * distance, 1);
        boolean blocked = neighbor.flow == Flow.BLOCKED;
        if (blocked) poses.rotateDegrees(Axis.ZP, 45);
        else {
            poses.rotate(Axis.ZP, (float) Math.atan2(n.y, n.x));
            if (neighbor.flow == Flow.IN) poses.rotateDegrees(Axis.ZP, 180);
        }
        submits.order(3).submitCustomGeometry(poses, RenderTypes.debugQuads(), (pose, v) -> {
            marker(pose, v, neighbor.flow, .025F, 0xFF15201D);
            marker(pose, v, neighbor.flow, 0, blocked ? 0xFFB8BFBD : 0xFF83EF70);
        });
        poses.popPose();
    }

    private static void marker(PoseStack.Pose pose, VertexConsumer v, Flow flow, float pad, int color) {
        float w = .034F + pad, end = .14F + pad;
        rect(pose, v, -end, -w, end, w, color);
        if (flow == Flow.BLOCKED) {
            rect(pose, v, -w, -end, w, end, color);
        } else {
            arrowHead(pose, v, 1, pad, color);
            if (flow == Flow.BOTH) arrowHead(pose, v, -1, pad, color);
        }
    }

    private static void arrowHead(PoseStack.Pose pose, VertexConsumer v, int sign, float pad, int color) {
        float base = sign * (.05F - pad), tip = sign * (.18F + 1.6F * pad), h = sign * (.108F + 1.6F * pad);
        v.addVertex(pose, base, h, 0).setColor(color);
        v.addVertex(pose, base, -h, 0).setColor(color);
        v.addVertex(pose, tip, 0, 0).setColor(color);
        v.addVertex(pose, tip, 0, 0).setColor(color);
    }

    private static void rect(PoseStack.Pose pose, VertexConsumer v, float x0, float y0, float x1, float y1, int color) {
        v.addVertex(pose, x0, y1, 0).setColor(color);
        v.addVertex(pose, x0, y0, 0).setColor(color);
        v.addVertex(pose, x1, y0, 0).setColor(color);
        v.addVertex(pose, x1, y1, 0).setColor(color);
    }
}
