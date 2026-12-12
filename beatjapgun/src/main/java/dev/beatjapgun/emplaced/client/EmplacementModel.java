package dev.beatjapgun.emplaced.client;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.QuadInstance;
import com.mojang.math.Axis;
import dev.beatjapgun.armory.Armory;
import java.util.HashMap;
import java.util.Map;
import java.util.function.BiConsumer;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.client.renderer.block.dispatch.BlockStateModelPart;
import net.minecraft.client.renderer.rendertype.RenderTypes;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.client.renderer.texture.TextureAtlas;
import net.minecraft.core.Direction;
import net.minecraft.resources.Identifier;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.client.event.ModelEvent;
import net.neoforged.neoforge.client.model.standalone.SimpleUnbakedStandaloneModel;
import net.neoforged.neoforge.client.model.standalone.StandaloneModelKey;
import org.jspecify.annotations.Nullable;

public final class EmplacementModel {
    static final String INFANTRY = "type92_infantry_gun";
    private static final Identifier BALU = Armory.id(INFANTRY + "_balu");
    private static final Map<String, EmplacementModel> MODELS = new HashMap<>();
    private static final Map<String, StandaloneModelKey<BlockStateModelPart>> PARTS = new HashMap<>();
    private static final Direction[] FACES = Direction.values();
    private static final Vec3 DRUM_AXIS = inclined(-35);
    private static final Vec3 LIFT = DRUM_AXIS.scale(11.5);

    // Model units. Only the 2x2 footprint starts at the north-west cell.
    private record Rig(double center, double y, double z, Vec3 delta) {
        Rig(double y, double z, double dz) { this(8, y, z, new Vec3(0, 0, dz)); }
    }

    static {
        add("maxim_type24", new Rig(14.5, 10.15, .8));
        add("type92_hmg", new Rig(14.5, 10.15, .65));
        add("mortar_82", new Rig(8, 2.48, 13.5, inclined(-45).scale(-.6)));
        add("type89_discharger", new Rig(8, 1.55, 10.7, inclined(-32).scale(-.52)));
        add("barrel_projector", new Rig(16, 14, 16, DRUM_AXIS.scale(-.55)));
        var infantry = new Rig(9.8, -1.8, .64);
        add(INFANTRY, infantry);
        add(BALU.getPath(), infantry);
        add("type41_mountain_gun", new Rig(9.8236, -4.8376, .72));
        add("bofors_75mm_mountain_gun", new Rig(10.783, 3.087, .78));
        add("type94_37mm_at_gun", new Rig(10.25, 5.95, .68));
        add("pak36", new Rig(10.0792, 5.4632, .73));
        add("type96_150mm_howitzer", new Rig(9.1785, .922, .85));
        add("sfh18", new Rig(7.665, 5.2335, .9));
    }

    private final Rig rig;
    private final StandaloneModelKey<BlockStateModelPart> base, yaw, pitch;
    private final @Nullable StandaloneModelKey<BlockStateModelPart> payload;

    private EmplacementModel(String id, Rig rig) {
        this.rig = rig;
        base = part(id + "/base");
        yaw = part(id + "/yaw");
        pitch = part(id + "/pitch");
        payload = id.equals("barrel_projector") ? part(id + "/payload") : null;
    }

    private static Vec3 inclined(double degrees) {
        double angle = Math.toRadians(degrees);
        return new Vec3(0, Math.cos(angle), Math.sin(angle));
    }

    private static void add(String id, Rig rig) { MODELS.put(id, new EmplacementModel(id, rig)); }

    private static StandaloneModelKey<BlockStateModelPart> part(String name) {
        String path = "block/emplaced/" + name;
        var key = new StandaloneModelKey<BlockStateModelPart>(() -> path);
        PARTS.put(path, key);
        return key;
    }

    static void register(ModelEvent.RegisterStandalone event) {
        PARTS.forEach((path, key) -> event.register(key, SimpleUnbakedStandaloneModel.simpleModelWrapper(Armory.id(path))));
    }

    public static EmplacementModel of(String id, @Nullable Identifier itemModel) {
        return MODELS.get(INFANTRY.equals(id) && BALU.equals(itemModel) ? BALU.getPath() : id);
    }

    public Pose rest(Direction facing, boolean loaded) {
        return new Pose(this, facing, 0, 0, 0, loaded ? 0 : -1);
    }

    public Pose pose(Direction facing, float yaw, float pitch, boolean loaded, float age, int interval) {
        float kick = Math.clamp(1 - age / Math.min(5, interval), 0, 1);
        float lift = loaded ? 0 : age >= 0 && age < 3 ? age / 3 : -1;
        return new Pose(this, facing, yaw, pitch, kick, lift);
    }

    public record Pose(EmplacementModel model, Direction facing, float yaw, float pitch, float kick, float lift) {
        public void forEachPart(PoseStack poses, BiConsumer<PoseStack, BlockStateModelPart> draw) {
            var models = Minecraft.getInstance().getModelManager();
            var rig = model.rig;
            double center = rig.center / 16;
            poses.pushPose();
            poses.translate(center, 0, center);
            poses.rotateDegrees(Axis.YP, 180 - facing.toYRot());
            poses.translate(-center, 0, -center);
            draw.accept(poses, models.getStandaloneModel(model.base));
            poses.translate(center, rig.y / 16, rig.z / 16);
            poses.rotateDegrees(Axis.YP, yaw);
            poses.pushPose();
            poses.translate(-center, -rig.y / 16, -rig.z / 16);
            draw.accept(poses, models.getStandaloneModel(model.yaw));
            poses.popPose();
            poses.rotateDegrees(Axis.XP, pitch);
            poses.translate(-center, -rig.y / 16, -rig.z / 16);
            poses.pushPose();
            poses.translate(0, kick * rig.delta.y / 16, kick * rig.delta.z / 16);
            draw.accept(poses, models.getStandaloneModel(model.pitch));
            poses.popPose();
            if (model.payload != null && lift >= 0) {
                poses.translate(0, lift * LIFT.y / 16, lift * LIFT.z / 16);
                draw.accept(poses, models.getStandaloneModel(model.payload));
            }
            poses.popPose();
        }

        public void submit(PoseStack poses, SubmitNodeCollector submits, int light, int color) {
            var type = color == -1 ? RenderTypes.entityCutout(TextureAtlas.LOCATION_BLOCKS)
                    : RenderTypes.entityTranslucent(TextureAtlas.LOCATION_BLOCKS);
            forEachPart(poses, (stack, part) -> submits.submitCustomGeometry(stack, type, (pose, vertices) -> {
                var tint = new QuadInstance();
                tint.setColor(color);
                tint.setLightCoords(light);
                tint.setOverlayCoords(OverlayTexture.NO_OVERLAY);
                for (var quad : part.getQuads(null)) vertices.putBakedQuad(pose, quad, tint);
                for (var face : FACES)
                    for (var quad : part.getQuads(face)) vertices.putBakedQuad(pose, quad, tint);
            }));
        }
    }
}
