package dev.beatjapgun.power.ropeway.client;

import dev.beatjapgun.BeatjapGun;
import dev.beatjapgun.power.ropeway.RopewayCargo;
import dev.beatjapgun.power.ropeway.RopewayPackets.Forget;
import dev.beatjapgun.power.ropeway.RopewayPackets.Load;
import dev.beatjapgun.power.ropeway.RopewayPackets.Motion;
import dev.beatjapgun.power.ropeway.RopewayPackets.Page;
import dev.beatjapgun.power.ropeway.RopewayPath;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import net.minecraft.core.BlockPos;
import net.minecraft.resources.Identifier;
import net.minecraft.util.context.ContextKey;
import net.minecraft.world.item.ItemStack;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.ClientPlayerNetworkEvent;
import net.neoforged.neoforge.client.event.ExtractLevelRenderStateEvent;
import net.neoforged.neoforge.client.event.SubmitCustomGeometryEvent;
import net.neoforged.neoforge.client.network.event.RegisterClientPayloadHandlersEvent;
import net.neoforged.neoforge.event.level.LevelEvent;
import net.neoforged.neoforge.event.tick.LevelTickEvent;

@EventBusSubscriber(modid = BeatjapGun.MOD_ID, value = Dist.CLIENT)
public final class RopewayClient {
    private static final ContextKey<List<RopewayRenderer>> FRAME = new ContextKey<>(
            Identifier.fromNamespaceAndPath(BeatjapGun.MOD_ID, "ropeway_frame"));
    private static final Map<Long, Snapshot> pending = new HashMap<>();
    private static final Map<Long, View> lines = new HashMap<>();
    private static final List<Runnable> changes = new ArrayList<>();
    private static long clock;

    private static final class Snapshot {
        final List<BlockPos> nodes = new ArrayList<>();
        final List<Load> loads = new ArrayList<>();
    }

    @SubscribeEvent public static void packets(RegisterClientPayloadHandlersEvent event) {
        event.register(Page.TYPE, (page, context) -> {
            if (context.player().level().dimension() != page.dimension()) return;
            var snapshot = pending.computeIfAbsent(page.id(), key -> new Snapshot());
            snapshot.nodes.addAll(page.nodes());
            snapshot.loads.addAll(page.loads());
            if (page.last()) {
                pending.remove(page.id());
                RopewayPath.create(snapshot.nodes).ifPresent(path -> {
                    double limit = path.length() / RopewayCargo.SPEED;
                    for (var load : snapshot.loads) {
                        if (!(load.travel() >= 0 && load.travel() <= limit) || load.stack().getCount() > 64) return;
                        limit = load.travel() - RopewayCargo.GAP_TICKS;
                    }
                    changes.add(() -> lines.put(page.id(), new View(path, snapshot.loads, page.tick(), page.running())));
                });
            }
        });
        event.register(Motion.TYPE, (motion, context) -> {
            if (motion.headCount() < 0 || motion.headCount() > 64 || motion.dispatch().getCount() > 64) return;
            // Bound prediction between frames. Apply all changes in wire order at the level tick.
            if (!motion.running()) {
                var view = lines.get(motion.id());
                if (view != null) view.pauseAt(motion.tick());
            }
            changes.add(() -> {
                var view = lines.get(motion.id());
                if (view != null) view.apply(motion);
            });
        });
        // The server drops the last watch even when a cache center jump skips client chunk unloads.
        event.register(Forget.TYPE, (packet, context) -> {
            pending.remove(packet.id());
            changes.add(() -> lines.remove(packet.id()));
        });
    }

    @SubscribeEvent public static void unload(LevelEvent.Unload event) {
        if (event.getLevel().isClientSide()) clear();
    }

    @SubscribeEvent public static void logout(ClientPlayerNetworkEvent.LoggingOut event) { clear(); }

    private static void clear() {
        changes.clear();
        pending.clear();
        lines.clear();
    }

    @SubscribeEvent public static void tick(LevelTickEvent.Post event) {
        var level = event.getLevel();
        if (level.isClientSide()) advance(level.tickRateManager().runsNormally());
    }

    private static void advance(boolean running) {
        if (running) clock++;
        // Packets arrive before the level tick. Its progress is already included in each anchor.
        for (var change : changes) change.run();
        changes.clear();
    }

    @SubscribeEvent public static void extract(ExtractLevelRenderStateEvent event) {
        var state = event.getRenderState();
        var frames = new ArrayList<RopewayRenderer>(lines.size());
        for (var view : lines.values()) {
            frames.add(RopewayRenderer.extract(event.getLevel(), event.getFrustum(), view.path,
                    view.buckets(state.worldPartialTicks)));
        }
        state.setRenderData(FRAME, frames);
    }

    @SubscribeEvent public static void submit(SubmitCustomGeometryEvent event) {
        var level = event.getLevelRenderState();
        var frames = level.getRenderData(FRAME);
        if (frames != null) for (var frame : frames)
            frame.submit(event.getPoseStack(), event.getSubmitNodeCollector(), level.cameraRenderState.pos);
    }

    private static final class Carrier {
        double departure;
        double shownTravel;
        ItemStack stack;

        Carrier(double departure, ItemStack stack) {
            this.departure = departure;
            this.stack = stack;
        }
    }

    private static final class View {
        final RopewayPath path;
        final List<Carrier> queue = new ArrayList<>();
        long base;
        long pendingStop = Long.MAX_VALUE;
        boolean running;

        View(RopewayPath path, List<Load> loads, long tick, boolean running) {
            this.path = path;
            for (var load : loads) {
                var carrier = new Carrier(tick - load.travel(), load.stack());
                // A parked bucket in the first snapshot has no incoming step to interpolate.
                if (load.travel() == limit(queue.size())) carrier.shownTravel = load.travel();
                queue.add(carrier);
            }
            anchor(tick, running);
        }

        private void anchor(long tick, boolean running) {
            this.running = running;
            base = running ? tick - clock : tick;
        }

        private double limit(int index) {
            return path.length() / RopewayCargo.SPEED - index * RopewayCargo.GAP_TICKS;
        }

        void pauseAt(long tick) {
            pendingStop = Math.min(pendingStop, tick);
        }

        void apply(Motion motion) {
            pendingStop = Long.MAX_VALUE;
            if (motion.delivered()) {
                if (queue.isEmpty()) return;
                queue.removeFirst();
                // Rebase at the old stops one tick before delivery. Followers can move on the delivery tick.
                for (int i = 0; i < queue.size(); i++) {
                    var carrier = queue.get(i);
                    carrier.departure = Math.max(carrier.departure, motion.tick() - 1 - limit(i + 1));
                }
            }
            if (!motion.dispatch().isEmpty()) queue.add(new Carrier(motion.tick(), motion.dispatch()));
            if (!queue.isEmpty() && queue.getFirst().stack.getCount() != motion.headCount()) {
                var head = queue.getFirst();
                head.stack = head.stack.copyWithCount(motion.headCount());
            }
            anchor(motion.tick(), motion.running());
        }

        List<RopewayRenderer.Bucket> buckets(float partial) {
            var buckets = new ArrayList<RopewayRenderer.Bucket>(queue.size());
            long now = running ? base + clock : base;
            boolean interpolate = running && now <= pendingStop;
            now = Math.min(now, pendingStop);
            for (int i = 0; i < queue.size(); i++) {
                var carrier = queue.get(i);
                double travel = now - carrier.departure;
                double current = Math.min(travel, limit(i));
                double previous = interpolate ? Math.clamp(travel - 1, 0, current) : current;
                // A clock correction can replay a step with a smaller partial tick.
                double travelAtFrame = previous + (current - previous) * partial;
                carrier.shownTravel = Math.max(carrier.shownTravel, travelAtFrame);
                buckets.add(new RopewayRenderer.Bucket(carrier.shownTravel * RopewayCargo.SPEED, carrier.stack));
            }
            return buckets;
        }
    }
}
