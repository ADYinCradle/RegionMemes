package dev.beatjapgun.power.ropeway;

import java.util.Arrays;
import java.util.HashSet;
import java.util.List;
import java.util.Optional;
import net.minecraft.core.BlockPos;
import net.minecraft.world.phys.Vec3;

/** One directed polyline shared by all buckets on the line. */
public final class RopewayPath {
    public static final int MAX_SEGMENT_LENGTH = 32;

    private final Vec3[] anchors;
    private final double[] distances;

    private RopewayPath(Vec3[] anchors, double[] distances) {
        this.anchors = anchors;
        this.distances = distances;
    }

    /** Validates the ordered station, optional towers and destination at connection or load time. */
    public static Optional<RopewayPath> create(List<BlockPos> nodes) {
        if (nodes.size() < 2 || new HashSet<>(nodes).size() != nodes.size()) return Optional.empty();
        var anchors = nodes.stream().map(pos -> Vec3.upFromBottomCenterOf(pos, 15.0 / 16)).toArray(Vec3[]::new);
        var distances = new double[anchors.length];
        for (int i = 1; i < anchors.length; i++) {
            double length = anchors[i - 1].distanceTo(anchors[i]);
            if (length > MAX_SEGMENT_LENGTH) return Optional.empty();
            distances[i] = distances[i - 1] + length;
        }
        return Optional.of(new RopewayPath(anchors, distances));
    }

    public double length() { return distances[distances.length - 1]; }
    public int nodeCount() { return anchors.length; }
    public Vec3 anchor(int index) { return anchors[index]; }
    public double distanceAtNode(int index) { return distances[index]; }

    /** Start node of the span containing this distance, taking the outgoing span at a tower. */
    public int segmentAt(double distance) {
        int i = Arrays.binarySearch(distances, distance);
        return Math.clamp(i >= 0 ? i : -i - 2, 0, anchors.length - 2);
    }

    /** World-space hanger position at a distance in blocks from the departure station. */
    public Vec3 positionAt(double distance) {
        if (distance <= 0) return anchors[0];
        if (distance >= length()) return anchors[anchors.length - 1];
        int index = Arrays.binarySearch(distances, distance);
        if (index >= 0) return anchors[index];
        int end = -index - 1;
        double start = distances[end - 1];
        return anchors[end - 1].lerp(anchors[end], (distance - start) / (distances[end] - start));
    }
}
