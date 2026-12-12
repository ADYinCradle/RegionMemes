package dev.beatjapgun.power.io.client;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import com.mojang.math.Axis;
import dev.beatjapgun.BeatjapGun;
import dev.beatjapgun.power.PoweredMachineBlock;
import dev.beatjapgun.power.WrenchItem;
import dev.beatjapgun.power.io.FaceMode;
import dev.beatjapgun.power.io.MachineIO;
import java.util.EnumMap;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.rendertype.RenderTypes;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.resources.Identifier;
import net.minecraft.util.context.ContextKey;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.ExtractLevelRenderStateEvent;
import net.neoforged.neoforge.client.event.SubmitCustomGeometryEvent;

@EventBusSubscriber(modid = BeatjapGun.MOD_ID, value = Dist.CLIENT)
public final class WrenchOverlay {
    private record Target(BlockPos pos, Direction hit, EnumMap<Direction, FaceMode> modes) {}
    private static final ContextKey<Target> TARGET = new ContextKey<>(Identifier.fromNamespaceAndPath(BeatjapGun.MOD_ID, "item_faces"));

    @SubscribeEvent public static void extract(ExtractLevelRenderStateEvent event) {
        var client = Minecraft.getInstance();
        event.getRenderState().setRenderData(TARGET, null);
        if (client.player == null || client.gui.screen() != null || !client.player.isHolding(s -> s.getItem() instanceof WrenchItem)
                || !(client.hitResult instanceof BlockHitResult hit) || hit.getType() != HitResult.Type.BLOCK) return;
        var pos = hit.getBlockPos();
        var entity = event.getLevel().getBlockEntity(pos);
        if (!(entity instanceof MachineIO machine) || entity.getBlockState().getValue(PoweredMachineBlock.DAMAGED)) return;
        var modes = new EnumMap<Direction, FaceMode>(Direction.class);
        for (var side : Direction.values()) modes.put(side, machine.itemFaces().mode(side));
        event.getRenderState().setRenderData(TARGET, new Target(pos, hit.getDirection(), modes));
    }

    @SubscribeEvent public static void submit(SubmitCustomGeometryEvent event) {
        var state = event.getLevelRenderState();
        var target = state.getRenderData(TARGET);
        if (target == null) return;
        var center = Vec3.atCenterOf(target.pos).subtract(state.cameraRenderState.pos);
        var poses = event.getPoseStack();
        target.modes.forEach((side, mode) -> {
            if (center.dot(side.getUnitVec3()) >= -.5) return;
            poses.pushPose();
            poses.translate(center);
            poses.rotate(side.getRotation());
            if (mode == FaceMode.OFF) poses.rotateDegrees(Axis.YP, 45);
            event.getSubmitNodeCollector().submitCustomGeometry(poses, RenderTypes.debugQuads(), (pose, vertices) -> {
                if (mode == FaceMode.OFF) {
                    quad(pose, vertices, -.34F, -.035F, .34F, .035F, 0xFFAAAAAA);
                    quad(pose, vertices, -.035F, -.34F, .035F, .34F, 0xFFAAAAAA);
                    return;
                }
                boolean selected = side == target.hit;
                float edge = selected ? .435F : .46F;
                int border = 0xEE000000 | mode.color;
                quad(pose, vertices, -edge, -edge, edge, edge, (selected ? 0x80000000 : 0x50000000) | mode.color);
                quad(pose, vertices, -.48F, -.48F, .48F, -edge, border);
                quad(pose, vertices, -.48F, edge, .48F, .48F, border);
                quad(pose, vertices, -.48F, -edge, -edge, edge, border);
                quad(pose, vertices, edge, -edge, .48F, edge, border);
            });
            poses.popPose();
        });
    }

    private static void quad(PoseStack.Pose pose, VertexConsumer vertices, float x0, float z0, float x1, float z1, int color) {
        vertices.addVertex(pose, x0, .502F, z0).setColor(color);
        vertices.addVertex(pose, x0, .502F, z1).setColor(color);
        vertices.addVertex(pose, x1, .502F, z1).setColor(color);
        vertices.addVertex(pose, x1, .502F, z0).setColor(color);
    }
}
