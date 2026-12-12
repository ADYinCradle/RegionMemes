package dev.beatjap.soldier.client;

import com.google.gson.Gson;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import dev.beatjap.Beatjap;
import java.io.IOException;
import java.io.UncheckedIOException;
import java.util.List;
import net.minecraft.resources.Identifier;
import net.minecraft.server.packs.resources.ResourceManager;
import net.minecraft.server.packs.resources.SimplePreparableReloadListener;
import net.minecraft.util.Mth;
import net.minecraft.util.profiling.ProfilerFiller;
import net.minecraft.world.entity.HumanoidArm;

final class CrewPoseLibrary extends SimplePreparableReloadListener<CrewPoseLibrary.Clips> {
    static final CrewPoseLibrary INSTANCE = new CrewPoseLibrary();
    static final int LAST = 8;
    private static final Identifier FILE = Identifier.fromNamespaceAndPath(Beatjap.MOD_ID, "animations/emplaced_crew_poses.json");
    private static final List<String> PARTS = List.of("head", "body", "rightArm", "leftArm", "rightLeg", "leftLeg");

    record Clip(float[][][] frames) {}
    record Prop(String id, List<Integer> visibleFrames, String mount, float[] offset, float[] rotationDeg,
                float[] anchorUV, float unitsPerTexel) {}
    record Clips(Clip guard, Clip bow, Clip offer, Prop prop, HumanoidArm mount, Identifier icon) {}
    private Clips clips;

    @Override
    protected Clips prepare(ResourceManager resources, ProfilerFiller profiler) {
        try (var reader = resources.openAsReader(FILE)) {
            var data = JsonParser.parseReader(reader).getAsJsonObject().getAsJsonObject("clips");
            var offer = data.getAsJsonObject("offer");
            var prop = new Gson().fromJson(offer.get("item"), Prop.class);
            var mount = switch (prop.mount()) {
                case "rightArm" -> HumanoidArm.RIGHT;
                case "leftArm" -> HumanoidArm.LEFT;
                default -> throw new IllegalArgumentException("Unknown crew hand " + prop.mount());
            };
            if (prop.offset().length != 3 || prop.rotationDeg().length != 3 || prop.anchorUV().length != 2)
                throw new IllegalArgumentException("Invalid crew item transform");
            return new Clips(read(data.getAsJsonObject("guard")), read(data.getAsJsonObject("bow")),
                    read(offer), prop, mount, Identifier.parse(prop.id()));
        } catch (IOException e) {
            throw new UncheckedIOException(e);
        }
    }

    private static Clip read(JsonObject clip) {
        var frames = clip.getAsJsonArray("frames");
        if (frames.size() != LAST + 1) throw new IllegalArgumentException("Expected crew frames F00 through F08");
        var result = new float[frames.size()][PARTS.size()][6];
        for (int i = 0; i < frames.size(); i++) {
            var frame = frames.get(i).getAsJsonObject();
            if (frame.get("frame").getAsInt() != i) throw new IllegalArgumentException("Out of order crew frame " + i);
            var parts = frame.getAsJsonObject("parts");
            for (int j = 0; j < PARTS.size(); j++) {
                var transform = parts.getAsJsonArray(PARTS.get(j));
                for (int k = 0; k < 6; k++)
                    result[i][j][k] = transform.get(k).getAsFloat() * (k < 3 ? 1 : Mth.DEG_TO_RAD);
            }
        }
        return new Clip(result);
    }

    @Override
    protected void apply(Clips loaded, ResourceManager resources, ProfilerFiller profiler) {
        clips = loaded;
    }

    static Clips clips() {
        return INSTANCE.clips;
    }
}
