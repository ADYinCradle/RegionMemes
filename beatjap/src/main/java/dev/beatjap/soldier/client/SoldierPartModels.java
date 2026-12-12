package dev.beatjap.soldier.client;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.mojang.blaze3d.platform.NativeImage;
import com.mojang.logging.LogUtils;
import dev.beatjap.Beatjap;
import java.io.IOException;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.EnumMap;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.concurrent.ConcurrentHashMap;
import net.minecraft.client.model.geom.ModelPart.Polygon;
import net.minecraft.client.model.geom.ModelPart.Vertex;
import net.minecraft.core.Direction;
import net.minecraft.resources.FileToIdConverter;
import net.minecraft.resources.Identifier;
import net.minecraft.server.packs.resources.ResourceManager;
import net.minecraft.server.packs.resources.SimplePreparableReloadListener;
import net.minecraft.util.profiling.ProfilerFiller;
import org.joml.Matrix4f;
import org.joml.Vector3f;
import org.jspecify.annotations.Nullable;
import org.slf4j.Logger;

final class SoldierPartModels extends SimplePreparableReloadListener<Map<Identifier, SoldierPartModels.Part>> {
    static final SoldierPartModels INSTANCE = new SoldierPartModels();
    private static final Logger LOGGER = LogUtils.getLogger();
    private static final FileToIdConverter GEOMETRY = new FileToIdConverter("geo/soldier_part", ".geo.json");
    private static final FileToIdConverter TEXTURES = new FileToIdConverter("textures/entity/soldier_part", ".png");
    private static final Set<Identifier> HELMETS = Set.of(Identifier.fromNamespaceAndPath(Beatjap.MOD_ID, "m35_helmet"),
            Identifier.fromNamespaceAndPath(Beatjap.MOD_ID, "type90_helmet"));
    private static final Identifier DOULI = Identifier.fromNamespaceAndPath(Beatjap.MOD_ID, "douli_hat");
    private static final Vector3f ZERO = new Vector3f();
    private static final Direction[] FACES = Direction.values();

    private final Set<Identifier> warned = ConcurrentHashMap.newKeySet();
    private volatile Map<Identifier, Part> parts = Map.of();

    @Override
    protected Map<Identifier, Part> prepare(ResourceManager resources, ProfilerFiller profiler) {
        Map<Identifier, Part> loaded = new HashMap<>();
        GEOMETRY.listMatchingResources(resources).forEach((file, resource) -> {
            Identifier id = GEOMETRY.fileToId(file);
            Identifier texture = TEXTURES.idToFile(id);
            try (var reader = resource.openAsReader()) {
                Part part = parse(JsonParser.parseReader(reader).getAsJsonObject(), texture, HELMETS.contains(id));
                try (var input = resources.open(texture); var image = NativeImage.read(input)) {
                    loaded.put(id, part);
                }
            } catch (IOException | RuntimeException problem) {
                warn(id, problem.toString());
            }
        });
        return Map.copyOf(loaded);
    }

    @Override
    protected void apply(Map<Identifier, Part> loaded, ResourceManager resources, ProfilerFiller profiler) {
        parts = loaded;
    }

    @Nullable Part get(Identifier id) {
        Part part = parts.get(id);
        if (part == null) warn(id, "geometry or texture unavailable");
        return part;
    }

    @Nullable Part headwear(Identifier asset) {
        return HELMETS.contains(asset) || DOULI.equals(asset) ? get(asset) : null;
    }

    private void warn(Identifier id, String reason) {
        if (warned.add(id)) LOGGER.warn("Skipping soldier part {}: {}", id, reason);
    }

    private static Part parse(JsonObject file, Identifier texture, boolean steelHelmet) {
        var geometries = file.getAsJsonArray("minecraft:geometry");
        if (!"1.12.0".equals(file.get("format_version").getAsString()) || geometries.size() != 1) {
            throw new IllegalArgumentException("Expected one Bedrock 1.12.0 geometry");
        }
        var geometry = geometries.get(0).getAsJsonObject();
        var description = geometry.getAsJsonObject("description");
        float width = number(description.get("texture_width"));
        float height = number(description.get("texture_height"));
        if (width <= 0 || height <= 0) throw new IllegalArgumentException("Invalid texture dimensions");

        Map<String, List<JsonObject>> children = new HashMap<>();
        Set<String> names = new HashSet<>();
        var pending = new ArrayDeque<PendingBone>();
        for (var element : geometry.getAsJsonArray("bones")) {
            var bone = element.getAsJsonObject();
            String name = bone.get("name").getAsString();
            if (!names.add(name)) throw new IllegalArgumentException("Duplicate bone " + name);
            if (bone.has("parent")) {
                children.computeIfAbsent(bone.get("parent").getAsString(), key -> new ArrayList<>()).add(bone);
            } else {
                pending.add(new PendingBone(bone, Mount.valueOf(name.toUpperCase(Locale.ROOT)), new Matrix4f()));
            }
        }

        Map<Mount, List<Polygon>> quads = new EnumMap<>(Mount.class);
        int shellFaces = 0;
        int visited = 0;
        while (!pending.isEmpty()) {
            var next = pending.removeFirst();
            var bone = next.bone();
            var transform = rotateAround(next.parentTransform(), bone, ZERO);
            if (bone.has("cubes")) {
                var faces = quads.computeIfAbsent(next.mount(), key -> new ArrayList<>());
                float inflate = bone.has("inflate") ? number(bone.get("inflate")) : 0;
                for (var cube : bone.getAsJsonArray("cubes")) {
                    // soldier_parts.py puts the vanilla armor shell first only on steel helmets.
                    boolean shell = steelHelmet && next.mount() == Mount.HEAD && faces.isEmpty();
                    bakeCube(faces, cube.getAsJsonObject(), transform, inflate, width, height);
                    if (shell) shellFaces = faces.size();
                }
            }
            for (var child : children.getOrDefault(bone.get("name").getAsString(), List.of())) {
                pending.add(new PendingBone(child, next.mount(), transform));
            }
            visited++;
        }
        if (visited != names.size()) throw new IllegalArgumentException("Bone parent missing or cyclic");
        var attachments = new ArrayList<Attachment>();
        quads.forEach((mount, faces) -> {
            if (!faces.isEmpty()) attachments.add(new Attachment(mount, List.copyOf(faces)));
        });
        if (attachments.isEmpty()) throw new IllegalArgumentException("No textured cubes");
        var head = quads.getOrDefault(Mount.HEAD, List.of());
        return new Part(texture, List.copyOf(attachments), List.copyOf(head.subList(shellFaces, head.size())));
    }

    private static void bakeCube(List<Polygon> output, JsonObject cube, Matrix4f boneTransform, float boneInflate,
            float textureWidth, float textureHeight) {
        var origin = vector(cube.get("origin"));
        var size = vector(cube.get("size"));
        float inflate = cube.has("inflate") ? number(cube.get("inflate")) : boneInflate;
        var min = new Vector3f(origin).sub(inflate, inflate, inflate);
        var max = new Vector3f(origin).add(size).add(inflate, inflate, inflate);
        if (size.x < 0 || size.y < 0 || size.z < 0 || min.x > max.x || min.y > max.y || min.z > max.z) {
            throw new IllegalArgumentException("Invalid cube bounds");
        }
        var transform = rotateAround(boneTransform, cube, new Vector3f(size).mul(0.5F).add(origin));
        var corners = new Vector3f[8];
        // All coordinates and pivots are relative to the mount, including child bones. Rotate in Y-up
        // source space, then reflect Y into Java's Y-down model space. X and Z keep their signs.
        for (int i = 0; i < corners.length; i++) {
            var point = new Vector3f((i & 1) == 0 ? min.x : max.x, (i & 2) == 0 ? min.y : max.y,
                    (i & 4) == 0 ? min.z : max.z);
            transform.transformPosition(point);
            point.y = -point.y;
            if (!point.isFinite()) throw new IllegalArgumentException("Non-finite cube corner");
            corners[i] = point;
        }
        var uv = cube.getAsJsonObject("uv");
        for (Direction face : FACES) {
            if (!uv.has(face.getSerializedName())) continue;
            var mapping = uv.getAsJsonObject(face.getSerializedName());
            float[] start = numbers(mapping.get("uv"), 2);
            float[] span = mapping.has("uv_size") ? numbers(mapping.get("uv_size"), 2) : switch (face) {
                case NORTH, SOUTH -> new float[]{size.x, size.y};
                case WEST, EAST -> new float[]{size.z, size.y};
                case UP, DOWN -> new float[]{size.x, size.z};
            };
            float u0 = start[0] / textureWidth;
            float v0 = start[1] / textureHeight;
            float u1 = (start[0] + span[0]) / textureWidth;
            float v1 = (start[1] + span[1]) / textureHeight;
            // Bedrock's down UV starts in the opposite corner. Keep signed spans for mirrored faces.
            int[] indices = switch (face) {
                case NORTH -> new int[]{2, 0, 1, 3};
                case SOUTH -> new int[]{7, 5, 4, 6};
                case WEST -> new int[]{6, 4, 0, 2};
                case EAST -> new int[]{3, 1, 5, 7};
                case UP -> new int[]{6, 2, 3, 7};
                case DOWN -> new int[]{5, 1, 0, 4};
            };
            // TL, BL, BR, TR reverses the winding after the Y reflection.
            var vertices = new Vertex[]{vertex(corners[indices[0]], u0, v0), vertex(corners[indices[1]], u0, v1),
                    vertex(corners[indices[2]], u1, v1), vertex(corners[indices[3]], u1, v0)};
            var normal = transform.transformDirection(new Vector3f(face.getStepX(), face.getStepY(), face.getStepZ()));
            normal.y = -normal.y;
            output.add(new Polygon(vertices, normal));
        }
    }

    private static Matrix4f rotateAround(Matrix4f parent, JsonObject object, Vector3f defaultPivot) {
        var pivot = object.has("pivot") ? vector(object.get("pivot")) : defaultPivot;
        if (!object.has("rotation")) return parent;
        var angles = vector(object.get("rotation")).mul((float) (Math.PI / 180));
        // Apply X, then Y, then Z around the pivot in the source coordinate system.
        return new Matrix4f(parent).translate(pivot).rotateZYX(angles.z, angles.y, angles.x)
                .translate(-pivot.x, -pivot.y, -pivot.z);
    }

    private static Vertex vertex(Vector3f point, float u, float v) {
        if (!Float.isFinite(u) || !Float.isFinite(v)) throw new IllegalArgumentException("Non-finite UV");
        return new Vertex(point.x, point.y, point.z, u, v);
    }

    private static Vector3f vector(JsonElement value) {
        float[] xyz = numbers(value, 3);
        return new Vector3f(xyz[0], xyz[1], xyz[2]);
    }

    private static float[] numbers(JsonElement value, int length) {
        var array = value.getAsJsonArray();
        if (array.size() != length) throw new IllegalArgumentException("Expected " + length + " coordinates");
        float[] result = new float[length];
        for (int i = 0; i < length; i++) result[i] = number(array.get(i));
        return result;
    }

    private static float number(JsonElement value) {
        if (!value.getAsJsonPrimitive().isNumber()) throw new IllegalArgumentException("Expected a number");
        float result = value.getAsFloat();
        if (!Float.isFinite(result)) throw new IllegalArgumentException("Expected a finite number");
        return result;
    }

    enum Mount { HEAD, BODY, RIGHT_ARM, LEFT_ARM, RIGHT_LEG, LEFT_LEG }

    record Part(Identifier texture, List<Attachment> attachments, List<Polygon> playerHead) {}

    record Attachment(Mount mount, List<Polygon> quads) {}

    private record PendingBone(JsonObject bone, Mount mount, Matrix4f parentTransform) {}
}
