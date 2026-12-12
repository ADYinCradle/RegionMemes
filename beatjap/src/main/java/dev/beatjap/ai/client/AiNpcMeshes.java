package dev.beatjap.ai.client;

import com.google.gson.JsonArray;
import com.google.gson.JsonParser;
import com.mojang.logging.LogUtils;
import dev.beatjap.Beatjap;
import dev.beatjap.ai.AiNpc;
import net.minecraft.resources.Identifier;
import net.minecraft.server.packs.resources.ResourceManager;
import net.minecraft.server.packs.resources.ResourceManagerReloadListener;
import net.minecraft.world.entity.EntityType;
import net.neoforged.neoforge.registries.DeferredHolder;
import org.slf4j.Logger;

import java.io.IOException;
import java.util.ArrayList;
import java.util.EnumMap;
import java.util.List;
import java.util.Map;

final class AiNpcMeshes implements ResourceManagerReloadListener {
    private static final Logger LOGGER = LogUtils.getLogger();
    static final AiNpcMeshes INSTANCE = new AiNpcMeshes();

    enum Role {
        DEEPSEEK(Beatjap.DEEPSEEK), CLAUDE(Beatjap.CLAUDE), CHATGPT(Beatjap.CHATGPT);

        final DeferredHolder<EntityType<?>, EntityType<AiNpc>> entity;
        final Identifier mesh;
        final Identifier texture;

        Role(DeferredHolder<EntityType<?>, EntityType<AiNpc>> entity) {
            this.entity = entity;
            this.mesh = entity.getId().withPath(name -> "meshes/" + name + ".json");
            this.texture = entity.getId().withPath(name -> "textures/entity/" + name + ".png");
        }
    }

    enum Part {
        BODY, HEAD, HAIR, SKIRT, SKIRT_FRONT, SKIRT_BACK, RIGHT_ARM, LEFT_ARM, RIGHT_FOREARM, LEFT_FOREARM,
        RIGHT_LEG, LEFT_LEG, WING_LEFT, WING_RIGHT, TAIL, TAIL_TIP;

        static Part parse(String label) {
            return switch (label) {
                case "head" -> HEAD;
                case "hair" -> HAIR;
                case "skirt" -> SKIRT;
                case "skirt_front" -> SKIRT_FRONT;
                case "skirt_back" -> SKIRT_BACK;
                case "right_arm" -> RIGHT_ARM;
                case "left_arm" -> LEFT_ARM;
                case "right_forearm" -> RIGHT_FOREARM;
                case "left_forearm" -> LEFT_FOREARM;
                case "right_leg" -> RIGHT_LEG;
                case "left_leg" -> LEFT_LEG;
                case "wing_l" -> WING_LEFT;
                case "wing_r" -> WING_RIGHT;
                case "tail" -> TAIL;
                case "tail_tip" -> TAIL_TIP;
                case "body" -> BODY;
                default -> throw new IllegalArgumentException("Unknown NPC part: " + label);
            };
        }
    }

    record Quad(float[] positions, float[] normal, float[] uv) {}

    private volatile Map<Role, Map<Part, List<Quad>>> models = Map.of();

    Map<Part, List<Quad>> get(Role role) {
        return models.getOrDefault(role, Map.of());
    }

    @Override
    public void onResourceManagerReload(ResourceManager resources) {
        var loaded = new EnumMap<Role, Map<Part, List<Quad>>>(Role.class);
        for (Role role : Role.values()) {
            try {
                loaded.put(role, load(resources, role.mesh));
            } catch (IOException | RuntimeException failure) {
                LOGGER.error("Unable to load NPC mesh {}", role.mesh, failure);
            }
        }
        models = Map.copyOf(loaded);
    }

    private static Map<Part, List<Quad>> load(ResourceManager resources, Identifier mesh) throws IOException {
        var parts = new EnumMap<Part, List<Quad>>(Part.class);
        try (var reader = resources.openAsReader(mesh)) {
            var quads = JsonParser.parseReader(reader).getAsJsonObject().getAsJsonArray("quads");
            for (var item : quads) {
                var raw = item.getAsJsonArray();
                // Each entry stores a joint, four vertices in model units, a normal and UV bounds.
                if (raw.size() != 4 || raw.get(1).getAsJsonArray().size() != 4) {
                    throw new IllegalArgumentException("Each mesh face must be a four-vertex quad");
                }
                var part = Part.parse(raw.get(0).getAsString());
                var vertices = raw.get(1).getAsJsonArray();
                float[] positions = new float[12];
                for (int vertex = 0; vertex < 4; vertex++) {
                    float[] coords = floats(vertices.get(vertex).getAsJsonArray(), 3);
                    for (int axis = 0; axis < 3; axis++) {
                        positions[vertex * 3 + axis] = coords[axis] / 16.0F;
                    }
                }
                parts.computeIfAbsent(part, ignored -> new ArrayList<>()).add(
                        new Quad(positions, floats(raw.get(2).getAsJsonArray(), 3),
                                floats(raw.get(3).getAsJsonArray(), 4)));
            }
        }
        parts.replaceAll((part, quads) -> List.copyOf(quads));
        return Map.copyOf(parts);
    }

    private static float[] floats(JsonArray array, int count) {
        if (array.size() != count) {
            throw new IllegalArgumentException("Expected " + count + " mesh coordinates");
        }
        float[] values = new float[count];
        for (int index = 0; index < count; index++) {
            values[index] = array.get(index).getAsFloat();
            if (!Float.isFinite(values[index])) {
                throw new IllegalArgumentException("Mesh coordinates must be finite");
            }
        }
        return values;
    }
}
