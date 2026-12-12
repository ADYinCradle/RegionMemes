package dev.beatjapgun.power.ropeway.client;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.QuadInstance;
import com.mojang.blaze3d.vertex.VertexConsumer;
import com.mojang.math.Axis;
import dev.beatjapgun.BeatjapGun;
import dev.beatjapgun.power.ropeway.RopewayPath;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.client.renderer.block.dispatch.BlockStateModelPart;
import net.minecraft.client.renderer.culling.Frustum;
import net.minecraft.client.renderer.item.ItemStackRenderState;
import net.minecraft.client.renderer.rendertype.RenderTypes;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.client.renderer.texture.TextureAtlas;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.resources.Identifier;
import net.minecraft.util.LightCoordsUtil;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.ModelEvent;
import net.neoforged.neoforge.client.model.standalone.SimpleUnbakedStandaloneModel;
import net.neoforged.neoforge.client.model.standalone.StandaloneModelKey;

/** Extract once per line per frame, then submit from the level render state. */
@EventBusSubscriber(modid = BeatjapGun.MOD_ID, value = Dist.CLIENT)
public final class RopewayRenderer {
    private static final Identifier BUCKET_ID = Identifier.fromNamespaceAndPath(BeatjapGun.MOD_ID, "block/ropeway_bucket");
    private static final StandaloneModelKey<BlockStateModelPart> BUCKET = new StandaloneModelKey<>(BUCKET_ID::toString);
    private static final Identifier STEEL = Identifier.fromNamespaceAndPath(BeatjapGun.MOD_ID, "textures/block/ropeway_winch.png");
    private static final float RADIUS = .4F / 16;
    private static final float JOINT = 13.5F / 16;

    @SubscribeEvent public static void register(ModelEvent.RegisterStandalone event) {
        event.register(BUCKET, SimpleUnbakedStandaloneModel.simpleModelWrapper(BUCKET_ID));
    }

    /** Interpolated distance in blocks from departure. The stack is borrowed only during extraction. */
    public record Bucket(double distance, ItemStack stack) {}

    private record Span(Vec3 start, Vec3 delta, int[] lights) {}
    private record Load(Vec3 eye, float eyeYaw, float yaw, float dock, float body, int light, ItemStackRenderState cargo) {}

    private final BlockStateModelPart bucket;
    private final List<Span> spans = new ArrayList<>();
    private final List<Load> loads = new ArrayList<>();

    private RopewayRenderer(BlockStateModelPart bucket) { this.bucket = bucket; }

    public static RopewayRenderer extract(ClientLevel level, Frustum frustum, RopewayPath path, Iterable<Bucket> buckets) {
        var client = Minecraft.getInstance();
        var frame = new RopewayRenderer(client.getModelManager().getStandaloneModel(BUCKET));
        for (int i = 1; i < path.nodeCount(); i++) {
            var start = path.anchor(i - 1);
            var end = path.anchor(i);
            if (!frustum.isVisible(new AABB(start, end).inflate(RADIUS * 2))) continue;
            var delta = end.subtract(start);
            int[] lights = new int[(int) Math.ceil(delta.length())];
            for (int j = 0; j < lights.length; j++) {
                var pos = BlockPos.containing(start.lerp(end, (j + .5) / lights.length));
                lights[j] = loaded(level, pos) ? LightCoordsUtil.getLightCoords(level, pos) : -1;
            }
            frame.spans.add(new Span(start, delta, lights));
        }
        for (var input : buckets) {
            double s = input.distance;
            var eye = path.positionAt(s);
            if (!frustum.isVisible(new AABB(eye, eye.subtract(0, 1, 0)).inflate(.45))) continue;
            int i = path.segmentAt(s);
            var start = eye.subtract(path.anchor(i));
            var end = eye.subtract(path.anchor(i + 1));
            float dock = Math.min(i == 0 ? dock(start) : 1, i + 2 == path.nodeCount() ? dock(end) : 1);
            float body = Math.min(i == 0 ? 1 : clearance(start), i + 2 == path.nodeCount() ? 1 : clearance(end));
            if (dock == 0 || body == 0) continue;
            var center = eye.subtract(0, dock * (1.5 + 7.5 * body) / 16, 0);
            var pos = BlockPos.containing(center);
            if (!loaded(level, pos)) continue;
            // The clamp turns with the cable. The basket trails it by one block.
            var tangent = path.positionAt(s + 1.0 / 16).subtract(path.positionAt(s - 1.0 / 16));
            var cargo = new ItemStackRenderState();
            client.getItemModelResolver().updateForTopItem(cargo, input.stack, ItemDisplayContext.GROUND, level, null, 0);
            frame.loads.add(new Load(eye, yaw(tangent), yaw(eye.subtract(path.positionAt(s - 1))), dock, body,
                    LightCoordsUtil.getLightCoords(level, pos), cargo));
        }
        return frame;
    }

    private static boolean loaded(ClientLevel level, BlockPos pos) {
        return level.getChunkSource().hasChunk(pos.getX() >> 4, pos.getZ() >> 4);
    }

    private static float yaw(Vec3 direction) { return (float) Math.atan2(direction.x, direction.z); }

    private static double edge(Vec3 offset) {
        return 16 * Math.max(Math.abs(offset.x), Math.abs(offset.z)) - 8;
    }

    private static float dock(Vec3 offset) {
        float t = (float) Math.clamp(Math.max(edge(offset) / 8, offset.y - 1.0 / 16), 0, 1);
        return t * t * (3 - 2 * t);
    }

    // Below the swivel the model is 11.5 px tall, with a 6.4 px corner radius.
    // Retract only while the floor would cross the tower plinth on a grade.
    private static float clearance(Vec3 offset) {
        double above = (12 + 16 * offset.y) / 11.5;
        return (float) Math.clamp(Math.max(above, edge(offset) / 6.5), 0, 1);
    }

    /** Use the unshifted pose stack and camera position from the same level frame. */
    public void submit(PoseStack poses, SubmitNodeCollector submits, Vec3 camera) {
        for (var span : spans) {
            poses.pushPose();
            poses.translate(span.start.subtract(camera));
            poses.rotate(Axis.YP, yaw(span.delta));
            poses.rotate(Axis.XP, (float) -Math.atan2(span.delta.y, span.delta.horizontalDistance()));
            submits.submitCustomGeometry(poses, RenderTypes.entitySolid(STEEL), (pose, vertices) -> {
                float length = (float) span.delta.length();
                for (int i = 0; i < span.lights.length; i++) {
                    int light = span.lights[i];
                    if (light == -1) continue;
                    float z0 = length * i / span.lights.length, z1 = length * (i + 1) / span.lights.length;
                    if (i == 0) z0 -= RADIUS;
                    if (i == span.lights.length - 1) z1 += RADIUS;
                    face(pose, vertices, z0, z1, 0, 1, light);
                    face(pose, vertices, z0, z1, 0, -1, light);
                    face(pose, vertices, z0, z1, 1, 0, light);
                    face(pose, vertices, z0, z1, -1, 0, light);
                }
            });
            poses.popPose();
        }
        for (var load : loads) {
            poses.pushPose();
            poses.translate(load.eye.subtract(camera));
            poses.scale(load.dock, load.dock, load.dock);
            poses.pushPose();
            poses.rotate(Axis.YP, load.eyeYaw);
            poses.translate(-.5, -15.0 / 16, -.5);
            var eyePose = poses.last().copy();
            poses.popPose();
            poses.rotate(Axis.YP, load.yaw);
            poses.translate(0, -1.5 / 16, 0);
            poses.scale(load.body, load.body, load.body);
            poses.pushPose();
            poses.translate(-.5, -JOINT, -.5);
            submits.submitCustomGeometry(poses, RenderTypes.entityCutout(TextureAtlas.LOCATION_BLOCKS), (pose, vertices) -> {
                var tint = new QuadInstance();
                tint.setColor(-1);
                tint.setLightCoords(load.light);
                tint.setOverlayCoords(OverlayTexture.NO_OVERLAY);
                for (var quad : bucket.getQuads(null)) {
                    // The two coplanar faces at the swivel move with different parts.
                    boolean clamp = quad.position0().y() > JOINT || quad.position1().y() > JOINT
                            || quad.position2().y() > JOINT || quad.position3().y() > JOINT
                            || quad.position0().y() == JOINT && quad.direction() == Direction.DOWN;
                    vertices.putBakedQuad(clamp ? eyePose : pose, quad, tint);
                }
            });
            poses.popPose();
            if (!load.cargo.isEmpty()) {
                var bounds = load.cargo.getModelBoundingBox();
                var bottom = bounds.getBottomCenter();
                double extent = Math.max(bounds.getXsize(), Math.max(bounds.getYsize(), bounds.getZsize()));
                float scale = (float) (.375 / Math.max(extent, 1.0 / 16));
                poses.translate(0, 3.0 / 16 - JOINT, 0);
                poses.scale(scale, scale, scale);
                poses.translate(-bottom.x, -bottom.y, -bottom.z);
                load.cargo.submit(poses, submits, load.light, OverlayTexture.NO_OVERLAY, 0);
            }
            poses.popPose();
        }
    }

    // One square strand, sampling the same steel as the station drum.
    private static void face(PoseStack.Pose pose, VertexConsumer vertices, float z0, float z1, int nx, int ny, int light) {
        float x = (nx + ny) * RADIUS, y = (ny - nx) * RADIUS;
        vertex(pose, vertices, x, y, z0, nx, ny, light);
        vertex(pose, vertices, -y, x, z0, nx, ny, light);
        vertex(pose, vertices, -y, x, z1, nx, ny, light);
        vertex(pose, vertices, x, y, z1, nx, ny, light);
    }

    private static void vertex(PoseStack.Pose pose, VertexConsumer vertices, float x, float y, float z, int nx, int ny, int light) {
        vertices.addVertex(pose, x, y, z).setColor(-1).setUv(1.5F / 16, 1.5F / 16)
                .setOverlay(OverlayTexture.NO_OVERLAY).setLight(light).setNormal(pose, nx, ny, 0);
    }
}
