package dev.beatjapgun.power.io.client.view;

import dev.beatjapgun.power.io.FaceMode;
import java.util.List;
import java.util.Map;
import java.util.function.Function;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import org.joml.Quaternionf;
import org.joml.Vector3f;
import org.jspecify.annotations.Nullable;

/** One camera per panel. All sides and flows are relative to the machine in world space. */
public final class MachineIoView {
    public static final int SIZE = 74;
    static final float DISTANCE = 1.3F, MIN_PROJECTION = .55F;
    private static final List<AABB> CUBE = List.of(new AABB(-.5, -.5, -.5, .5, .5, .5));
    private float yaw, pitch = 30;
    private boolean showNeighbors = true;

    public enum Flow { NONE, IN, OUT, BOTH, BLOCKED }
    public record Neighbor(BlockState state, Flow flow) {}

    public MachineIoView(Direction front) {
        yaw = front.toYRot() - 30;
    }

    public void setShowNeighbors(boolean show) { showNeighbors = show; }

    /** Forward left-drag deltas in GUI pixels. */
    public void drag(double dx, double dy) {
        yaw = (float) ((yaw + dx * 2) % 360);
        pitch = (float) Math.clamp(pitch + dy * 2, -90, 90);
    }

    private Quaternionf rotation() {
        return new Quaternionf().rotationX((float) Math.toRadians(pitch)).rotateY((float) Math.toRadians(yaw));
    }

    // Fit the diagonal of the central cube or the outer corners of the 45% neighbors.
    private float scale() { return showNeighbors ? 23 : 40; }

    static float markerDistance(float length) { return .9F + .45F * (1 - length); }

    /** Hover only. A marker must never turn a click into a face edit. */
    public @Nullable Direction neighborAt(double x, double y, Map<Direction, Neighbor> neighbors) {
        var rotation = rotation();
        Direction nearest = null;
        double best = 6, u = x - SIZE / 2, v = SIZE / 2 - y;
        for (var entry : neighbors.entrySet()) {
            var normal = rotation.transform(entry.getKey().step());
            float length = (float) Math.hypot(normal.x, normal.y);
            float offset = scale() * DISTANCE;
            double distance = Math.hypot(u - normal.x * offset, v - normal.y * offset);
            if (length >= MIN_PROJECTION && entry.getValue().flow != Flow.NONE) {
                offset = scale() * markerDistance(length);
                distance = Math.min(distance, Math.hypot(u - normal.x * offset, v - normal.y * offset));
            }
            if (distance < best) {
                best = distance;
                nearest = entry.getKey();
            }
        }
        return nearest;
    }

    /** Coordinates are local to the viewport, with (0,0) at its top left. */
    public @Nullable Direction pick(double x, double y) {
        if (x < 0 || x >= SIZE || y < 0 || y >= SIZE) return null;
        float u = (float) (x - SIZE / 2) / scale(), v = (float) (SIZE / 2 - y) / scale();
        var rotation = rotation();
        var from = new Vec3(rotation.transformInverse(u, v, 2, new Vector3f()));
        var to = new Vec3(rotation.transformInverse(u, v, -2, new Vector3f()));
        var hit = AABB.clip(CUBE, from, to, BlockPos.ZERO);
        return hit == null ? null : hit.getDirection();
    }

    /** Supply loaded, non-air neighbors only. The mode lookup is consumed during extraction. */
    public void extract(GuiGraphicsExtractor g, int x, int y, BlockState machine, Function<Direction, FaceMode> modes,
            Map<Direction, Neighbor> neighbors, @Nullable Direction selected) {
        g.fill(x, y, x + SIZE, y + SIZE, 0xFF202D2B);
        MachineIoRenderer.extract(g, x, y, rotation(), scale(), machine, modes, showNeighbors ? neighbors : Map.of(), selected);
    }
}
