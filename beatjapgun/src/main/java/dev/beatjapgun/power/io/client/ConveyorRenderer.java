package dev.beatjapgun.power.io.client;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import dev.beatjapgun.BeatjapGun;
import dev.beatjapgun.power.io.BeltMotion;
import dev.beatjapgun.power.io.ConveyorBeltBlock;
import dev.beatjapgun.power.io.ConveyorBeltEntity;
import dev.beatjapgun.power.io.SortingBeltBlock;
import dev.beatjapgun.power.io.SortingBeltBlock.Route;
import dev.beatjapgun.power.io.SortingBeltEntity;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.client.renderer.blockentity.BlockEntityRenderer;
import net.minecraft.client.renderer.blockentity.state.BlockEntityRenderState;
import net.minecraft.client.renderer.feature.ModelFeatureRenderer;
import net.minecraft.client.renderer.item.ItemModelResolver;
import net.minecraft.client.renderer.item.ItemStackRenderState;
import net.minecraft.client.renderer.state.level.CameraRenderState;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.EntityRenderersEvent;
import net.neoforged.neoforge.client.network.event.RegisterClientPayloadHandlersEvent;
import net.neoforged.neoforge.event.level.ChunkEvent;
import net.neoforged.neoforge.event.level.LevelEvent;
import net.neoforged.neoforge.event.tick.LevelTickEvent;
import org.jspecify.annotations.Nullable;

@EventBusSubscriber(modid = BeatjapGun.MOD_ID, value = Dist.CLIENT)
public final class ConveyorRenderer implements BlockEntityRenderer<ConveyorBeltEntity, ConveyorRenderer.State> {
    private static final Map<Long, BeltMotion> tracked = new LinkedHashMap<>();
    private static final Map<Long, BeltMotion> starts = new HashMap<>();
    private static Map<BlockPos, List<BeltMotion>> visible = new HashMap<>();
    private final ItemModelResolver models;

    private ConveyorRenderer(ItemModelResolver models) { this.models = models; }

    private record Load(ItemStackRenderState model, Vec3 position) {}
    public static final class State extends BlockEntityRenderState {
        private final List<Load> loads = new ArrayList<>(2);
        private double loadSize;
        private final ItemStackRenderState sample = new ItemStackRenderState();
        private Direction plate;
    }

    @SubscribeEvent public static void register(EntityRenderersEvent.RegisterRenderers event) {
        event.registerBlockEntityRenderer(ConveyorBeltBlock.ENTITY.get(), context -> new ConveyorRenderer(context.itemModelResolver()));
    }

    @SubscribeEvent public static void packets(RegisterClientPayloadHandlersEvent event) {
        event.register(BeltMotion.TYPE, (packet, context) -> receive(packet));
    }

    // Keep the first predicted position across a batch, including a remove/add handoff.
    private static void receive(BeltMotion packet) {
        long id = packet.id();
        if (packet.stack().isEmpty()) {
            var departing = tracked.remove(id);
            if (departing != null) starts.putIfAbsent(id, departing);
            return;
        }
        var previous = tracked.put(id, packet);
        if (previous == null) return;
        if (previous.route() == Route.PENDING && packet.route() != Route.PENDING) {
            var start = starts.computeIfAbsent(id, key -> previous);
            if (start.pos().equals(packet.pos()))
                starts.put(id, new BeltMotion(id, start.pos(), packet.stack(), start.progress(), start.step(), packet.route()));
        } else if ((previous.step() == 0 || packet.step() == 0) && previous.pos().equals(packet.pos())) {
            // Stops and restarts include this tick's move even before the sorter decides.
            starts.putIfAbsent(id, previous);
        }
    }

    // A fresh chunk precedes its cargo snapshot, even when we leave and return in one tick.
    @SubscribeEvent public static void loaded(ChunkEvent.Load event) {
        if (event.getLevel().isClientSide()) {
            long chunk = event.getChunk().getPos().pack();
            tracked.values().removeIf(m -> ChunkPos.pack(m.pos()) == chunk);
            starts.values().removeIf(m -> ChunkPos.pack(m.pos()) == chunk);
        }
    }

    @SubscribeEvent public static void clear(LevelEvent.Unload event) {
        if (event.getLevel().isClientSide()) {
            tracked.clear();
            starts.clear();
            visible.clear();
        }
    }

    // The server hands off at chunk boundaries, even if a viewer tracks just one side.
    private static BlockPos exit(BlockPos pos, BlockState state, Route route) {
        return state.getBlock() instanceof SortingBeltBlock
                ? pos.relative(route.direction(state.getValue(ConveyorBeltBlock.FACING))) : ConveyorBeltBlock.exit(pos, state);
    }

    private static boolean accepts(BlockState target, BlockState state, Route route) {
        return target.getBlock() instanceof ConveyorBeltBlock
                && ConveyorBeltBlock.input(target) == route.direction(state.getValue(ConveyorBeltBlock.FACING)).getOpposite();
    }

    private static BeltMotion advance(Level level, BeltMotion motion) {
        if (motion.step() == 0) return motion;
        var pos = motion.pos();
        var state = level.getBlockState(pos);
        if (!(state.getBlock() instanceof ConveyorBeltBlock)) return motion;
        var route = motion.route();
        int progress = motion.progress() + motion.step();
        if (route == Route.PENDING && progress >= 5)
            return new BeltMotion(motion.id(), pos, motion.stack(), 5, 0, route);
        if (progress >= 10) {
            var next = exit(pos, state, route);
            if (ChunkPos.pack(next) == ChunkPos.pack(pos)) {
                var target = level.getBlockState(next);
                if (accepts(target, state, route)) {
                    route = target.getBlock() instanceof SortingBeltBlock ? Route.PENDING : Route.STRAIGHT;
                    return new BeltMotion(motion.id(), next, motion.stack(), progress - 10, motion.step(), route);
                }
            }
            // Hold the last interpolated step until the server hands off or removes this parcel.
            return new BeltMotion(motion.id(), pos, motion.stack(), progress, 0, route);
        }
        return new BeltMotion(motion.id(), pos, motion.stack(), progress, motion.step(), route);
    }

    // Draw up to a post-move packet once.
    private static @Nullable BeltMotion transition(Level level, BeltMotion motion) {
        var start = starts.get(motion.id());
        if (start == null) return null;
        int end = motion.progress();
        if (!start.pos().equals(motion.pos())) {
            if (start.route() == Route.PENDING) return null;
            var state = level.getBlockState(start.pos());
            if (!(state.getBlock() instanceof ConveyorBeltBlock)
                    || !exit(start.pos(), state, start.route()).equals(motion.pos())
                    || !accepts(level.getBlockState(motion.pos()), state, start.route())) return null;
            end += 10;
        }
        if (end <= start.progress()) return null;
        return new BeltMotion(motion.id(), start.pos(), motion.stack(), start.progress(), end - start.progress(), start.route());
    }

    // Speed updates carry the pre-move position.
    // Let the simulation catch up without redrawing part of the same belt backwards.
    private static BeltMotion interpolate(BeltMotion motion) {
        if (motion.step() == 0) return motion;
        for (var previous : visible.getOrDefault(motion.pos(), List.of())) {
            if (previous.id() != motion.id()) continue;
            int start = previous.progress() + previous.step();
            if (previous.route() == Route.PENDING) start = Math.min(start, 5);
            if (start <= motion.progress()) break;
            int step = Math.max(0, motion.progress() + motion.step() - start);
            return new BeltMotion(motion.id(), motion.pos(), motion.stack(), start, step, motion.route());
        }
        return motion;
    }

    @SubscribeEvent public static void tick(LevelTickEvent.Post event) {
        var level = event.getLevel();
        if (!level.isClientSide() || !level.tickRateManager().runsNormally()) return;
        Map<BlockPos, List<BeltMotion>> frame = HashMap.newHashMap(visible.size());
        var chunks = level.getChunkSource();
        for (var it = tracked.entrySet().iterator(); it.hasNext(); ) {
            var entry = it.next();
            var motion = entry.getValue();
            var pos = motion.pos();
            // Teleports can move the cache center past a chunk without firing Unload.
            if (!chunks.hasChunk(pos.getX() >> 4, pos.getZ() >> 4)) {
                it.remove();
                continue;
            }
            var draw = transition(level, motion);
            if (draw == null) {
                draw = motion;
                entry.setValue(advance(level, motion));
            }
            var loads = frame.computeIfAbsent(draw.pos(), key -> new ArrayList<>(2));
            loads.add(interpolate(draw));
            // Keep the stopped inlet pair in visible so restart interpolates from the same positions.
            if (loads.size() == 2 && loads.getFirst().step() == 0 && loads.getLast().step() == 0) {
                int head = loads.getFirst().progress() >= loads.getLast().progress() ? 0 : 1;
                var front = loads.get(head);
                if (front.progress() < 5 && loads.get(1 - head).progress() == 0)
                    loads.set(head, new BeltMotion(front.id(), front.pos(), front.stack(), 5, 0, front.route()));
            }
        }
        starts.clear();
        visible = frame;
    }

    @Override public State createRenderState() { return new State(); }
    @Override public int getViewDistance() { return 32; }
    @Override public AABB getRenderBoundingBox(ConveyorBeltEntity belt) {
        return new AABB(belt.getBlockPos()).expandTowards(0, 1, 0).inflate(.25);
    }

    @Override public boolean shouldRender(ConveyorBeltEntity belt, Vec3 camera) {
        return (visible.containsKey(belt.getBlockPos()) || belt instanceof SortingBeltEntity sorter && !sorter.sample().isEmpty())
                && camera.closerThan(Vec3.atCenterOf(belt.getBlockPos()), 32);
    }

    private static Vec3 point(BlockState state, Route route, double t) {
        if (t <= .5 || route == Route.STRAIGHT) return ConveyorBeltBlock.point(state, t);
        var center = new Vec3(.5, .5, .5);
        if (route == Route.PENDING) return center;
        return center.add(route.direction(state.getValue(ConveyorBeltBlock.FACING)).getUnitVec3().scale(t - .5));
    }

    private static Vec3 position(ConveyorBeltEntity belt, Route route, double t) {
        var state = belt.getBlockState();
        if (t <= 1) return point(state, route, t);
        var pos = belt.getBlockPos();
        var next = exit(pos, state, route);
        var target = belt.getLevel().getBlockState(next);
        if (!accepts(target, state, route)) return point(state, route, 1);
        return Vec3.atLowerCornerOf(next.subtract(pos)).add(ConveyorBeltBlock.point(target, t - 1));
    }

    @Override public void extractRenderState(ConveyorBeltEntity belt, State state, float partialTick,
            Vec3 camera, ModelFeatureRenderer.@Nullable CrumblingOverlay breaking) {
        BlockEntityRenderer.super.extractRenderState(belt, state, partialTick, camera, breaking);
        state.loads.clear();
        state.sample.clear();
        if (belt instanceof SortingBeltEntity sorter && !sorter.sample().isEmpty()) {
            var block = belt.getBlockState();
            state.plate = block.getValue(SortingBeltBlock.TURN).direction(block.getValue(ConveyorBeltBlock.FACING)).getOpposite();
            models.updateForTopItem(state.sample, sorter.sample(), ItemDisplayContext.GUI, belt.getLevel(), null, 0);
        }
        for (var motion : visible.getOrDefault(belt.getBlockPos(), List.of())) {
            var model = new ItemStackRenderState();
            models.updateForTopItem(model, motion.stack(), ItemDisplayContext.GROUND, belt.getLevel(), null, (int) motion.id());
            double t = (motion.progress() + partialTick * motion.step()) / 10.0;
            state.loads.add(new Load(model, position(belt, motion.route(), t)));
        }
        state.loadSize = .39;
        if (belt instanceof SortingBeltEntity && state.loads.size() == 2) {
            // Across a corner the centers are closer than the belt gap. Fit both rotating diagonals.
            var delta = state.loads.getFirst().position.subtract(state.loads.getLast().position);
            if (delta.x != 0 && delta.z != 0)
                state.loadSize = Math.min(state.loadSize, delta.horizontalDistance() / Math.sqrt(2));
        }
    }

    @Override public void submit(State state, PoseStack poses, SubmitNodeCollector submits, CameraRenderState camera) {
        if (!state.sample.isEmpty()) {
            poses.pushPose();
            poses.translate(.5, .5, .5);
            poses.rotateDegrees(Axis.YP, -state.plate.toYRot());
            poses.pushPose();
            poses.translate(0, -5 / 16.0, .507);
            BeltLoaderRenderer.submitIcon(state.sample, .24, poses, submits, state.lightCoords);
            poses.popPose();
            poses.translate(0, .007, 5.5 / 16);
            poses.rotateDegrees(Axis.XP, -90);
            BeltLoaderRenderer.submitIcon(state.sample, .19, poses, submits, state.lightCoords);
            poses.popPose();
        }
        for (var load : state.loads) {
            var bounds = load.model.getModelBoundingBox();
            var bottom = bounds.getBottomCenter();
            var offset = camera.pos.subtract(Vec3.atLowerCornerOf(state.blockPos).add(load.position));
            float scale = (float) (state.loadSize / Math.max(.25, Math.max(bounds.getYsize(), Math.max(bounds.getXsize(), bounds.getZsize()))));
            poses.pushPose();
            poses.translate(load.position.x, load.position.y + .02, load.position.z);
            poses.rotate(Axis.YP, (float) Math.atan2(offset.x, offset.z));
            poses.scale(scale, scale, scale);
            poses.translate(-bottom.x, -bottom.y, -bottom.z);
            load.model.submit(poses, submits, state.lightCoords, OverlayTexture.NO_OVERLAY, 0);
            poses.popPose();
        }
    }
}
