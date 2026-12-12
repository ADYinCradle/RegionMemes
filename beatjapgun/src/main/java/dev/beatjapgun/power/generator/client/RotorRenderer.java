package dev.beatjapgun.power.generator.client;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import dev.beatjapgun.BeatjapGun;
import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.power.PoweredMachineBlock;
import dev.beatjapgun.power.generator.AmbientGeneratorBlockEntity;
import dev.beatjapgun.power.generator.GeneratorBlock;
import dev.beatjapgun.power.generator.GeneratorKind;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.client.renderer.blockentity.BlockEntityRenderer;
import net.minecraft.client.renderer.blockentity.state.BlockEntityRenderState;
import net.minecraft.client.renderer.feature.ModelFeatureRenderer;
import net.minecraft.client.renderer.rendertype.RenderTypes;
import net.minecraft.client.renderer.state.level.CameraRenderState;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.core.Direction;
import net.minecraft.resources.Identifier;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.EntityRenderersEvent;
import org.joml.Vector3f;
import org.jspecify.annotations.Nullable;

@EventBusSubscriber(modid = BeatjapGun.MOD_ID, value = Dist.CLIENT)
public final class RotorRenderer implements BlockEntityRenderer<AmbientGeneratorBlockEntity, RotorRenderer.State> {
    private static final Identifier WHEEL = Armory.id("textures/entity/water_wheel.png");
    private static final Identifier SAILS = Armory.id("textures/entity/wind_turbine_blades.png");
    private static final List<Vertex> WATER_MESH = RotorMesh.wheel(), WIND_MESH = RotorMesh.sails();

    public static final class State extends BlockEntityRenderState {
        private boolean wind;
        private float yaw, angle;
    }

    @SubscribeEvent public static void register(EntityRenderersEvent.RegisterRenderers event) {
        event.registerBlockEntityRenderer(GeneratorBlock.AMBIENT_ENTITY.get(), context -> new RotorRenderer());
    }

    @Override public State createRenderState() { return new State(); }
    @Override public boolean shouldRenderOffScreen() { return true; }

    @Override public AABB getRenderBoundingBox(AmbientGeneratorBlockEntity machine) {
        var facing = machine.getBlockState().getValue(PoweredMachineBlock.FACING);
        boolean acrossX = facing.getAxis() == Direction.Axis.Z;
        return new AABB(machine.getBlockPos()).inflate(acrossX ? 1 : 0, 1, acrossX ? 0 : 1)
                .expandTowards(facing.getStepX() * .6, machine.kind == GeneratorKind.WIND ? 5 / 16.0 : 0, facing.getStepZ() * .6);
    }

    @Override public void extractRenderState(AmbientGeneratorBlockEntity machine, State state, float partialTick,
            Vec3 camera, ModelFeatureRenderer.@Nullable CrumblingOverlay breaking) {
        BlockEntityRenderer.super.extractRenderState(machine, state, partialTick, camera, breaking);
        state.wind = machine.kind == GeneratorKind.WIND;
        state.yaw = 180 - machine.getBlockState().getValue(PoweredMachineBlock.FACING).toYRot();
        state.angle = machine.rotorAngle(partialTick);
    }

    @Override public void submit(State state, PoseStack poses, SubmitNodeCollector submits, CameraRenderState camera) {
        var mesh = state.wind ? WIND_MESH : WATER_MESH;
        int light = state.lightCoords;
        poses.pushPose();
        poses.translate(.5F, state.wind ? 13 / 16F : .5F, .5F);
        poses.rotateDegrees(Axis.YP, state.yaw);
        poses.translate(0, 0, -.5F);
        poses.rotateDegrees(Axis.ZP, state.angle);
        submits.submitCustomGeometry(poses, RenderTypes.entitySolid(state.wind ? SAILS : WHEEL), (pose, vertices) -> {
            for (var vertex : mesh) {
                vertices.addVertex(pose, vertex.position).setColor(-1).setUv(vertex.u, vertex.v)
                        .setOverlay(OverlayTexture.NO_OVERLAY).setLight(light).setNormal(pose, vertex.normal);
            }
        });
        poses.popPose();
    }

    private record Vertex(Vector3f position, Vector3f normal, float u, float v) {}
    private record UV(int u0, int v0, int u1, int v1) {}

    // Bake once in pixel coordinates relative to the north-facing axle.
    private static final class RotorMesh {
        private static final UV TIMBER = new UV(0, 0, 8, 5), EDGE = new UV(0, 6, 8, 9),
                PADDLE = new UV(8, 0, 16, 5), GRAIN = new UV(8, 6, 12, 10);
        private static final UV FRONT = new UV(0, 0, 8, 12), BACK = new UV(8, 0, 16, 12),
                WOOD = new UV(0, 0, 2, 12), END = new UV(0, 12, 8, 16);
        private final List<Vertex> vertices = new ArrayList<>();
        private float rotation;

        static List<Vertex> wheel() {
            var mesh = new RotorMesh();
            mesh.box(-2.5F, -2.5F, -9, 2.5F, 2.5F, 0, GRAIN, GRAIN, EDGE, EDGE);
            for (int i = 0; i < 12; i++) {
                mesh.rotation = (float) Math.toRadians(i * 30);
                mesh.box(-5.76F, 19.25F, -8, 5.76F, 21.5F, -6.5F, TIMBER, TIMBER, GRAIN, EDGE);
                mesh.box(-5.76F, 19.25F, -2.5F, 5.76F, 21.5F, -1, TIMBER, TIMBER, GRAIN, EDGE);
                mesh.box(-1.6F, 16.5F, -6.5F, 1.6F, 20.5F, -2.5F, GRAIN, GRAIN, PADDLE, PADDLE);
                if (i % 3 == 0) mesh.box(1, -1, -7.9F, 20, 1, -6.6F, TIMBER, TIMBER, GRAIN, EDGE);
            }
            return List.copyOf(mesh.vertices);
        }

        static List<Vertex> sails() {
            var mesh = new RotorMesh();
            mesh.box(-2, -2, -4, 2, 2, 0, END, END, END, END);
            for (int i = 0; i < 4; i++) {
                mesh.rotation = (float) Math.toRadians(i * 90);
                mesh.box(0, 2, -3, 5.5F, 20, -1, FRONT, BACK, WOOD, END);
            }
            return List.copyOf(mesh.vertices);
        }

        private Vector3f point(float x, float y, float z) {
            return new Vector3f(x / 16, y / 16, z / 16).rotateZ(rotation);
        }

        private void box(float x0, float y0, float z0, float x1, float y1, float z1,
                UV front, UV back, UV side, UV cap) {
            // Miter the two rings where adjacent 30-degree sections meet.
            float inset = front == TIMBER && y0 > 0 ? .604F : 0;
            var a = point(x0, y1, z0);
            var b = point(x0 + inset, y0, z0);
            var c = point(x1 - inset, y0, z0);
            var d = point(x1, y1, z0);
            var e = point(x0, y1, z1);
            var f = point(x0 + inset, y0, z1);
            var g = point(x1 - inset, y0, z1);
            var h = point(x1, y1, z1);
            face(front, d, c, b, a);
            face(back, e, f, g, h);
            face(side, a, b, f, e);
            face(side, h, g, c, d);
            if (cap == PADDLE || front == GRAIN) {
                face(cap, d, a, e, h);
                face(cap, b, c, g, f);
            } else {
                face(cap, a, e, h, d);
                face(cap, f, b, c, g);
            }
        }

        private void face(UV uv, Vector3f a, Vector3f b, Vector3f c, Vector3f d) {
            var normal = new Vector3f(b).sub(a).cross(new Vector3f(d).sub(a)).normalize();
            vertices.add(new Vertex(a, normal, uv.u0 / 16F, uv.v0 / 16F));
            vertices.add(new Vertex(b, normal, uv.u0 / 16F, uv.v1 / 16F));
            vertices.add(new Vertex(c, normal, uv.u1 / 16F, uv.v1 / 16F));
            vertices.add(new Vertex(d, normal, uv.u1 / 16F, uv.v0 / 16F));
        }
    }
}
