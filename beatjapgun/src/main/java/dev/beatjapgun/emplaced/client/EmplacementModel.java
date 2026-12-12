package dev.beatjapgun.emplaced.client;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.QuadInstance;
import com.mojang.math.Axis;
import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.emplaced.EmplacementBlockEntity;
import dev.beatjapgun.emplaced.EmplacementConfig.Kind;
import dev.beatjapgun.emplaced.EmplacementRig;
import java.util.EnumMap;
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
    private static final Map<Kind, EmplacementModel> MODELS = new EnumMap<>(Kind.class);
    private static final EmplacementModel CAPTURED;
    private static final Map<String, StandaloneModelKey<BlockStateModelPart>> PARTS = new HashMap<>();
    private static final Direction[] FACES = Direction.values();
    private static final Vec3 LIFT = EmplacementRig.of(Kind.BARREL_PROJECTOR).tip().normalize().scale(11.5);

    static {
        for (var kind : Kind.values()) MODELS.put(kind, new EmplacementModel(kind.id(), kind));
        CAPTURED = new EmplacementModel(EmplacementBlockEntity.BALU_MODEL.getPath(), Kind.TYPE92_INFANTRY_GUN);
    }

    private final EmplacementRig rig;
    private final StandaloneModelKey<BlockStateModelPart> base, yaw, pitch;
    private final @Nullable StandaloneModelKey<BlockStateModelPart> payload;

    private EmplacementModel(String id, Kind kind) {
        rig = EmplacementRig.of(kind);
        base = part(id + "/base");
        yaw = part(id + "/yaw");
        pitch = part(id + "/pitch");
        payload = kind == Kind.BARREL_PROJECTOR ? part(id + "/payload") : null;
    }

    private static StandaloneModelKey<BlockStateModelPart> part(String name) {
        String path = "block/emplaced/" + name;
        var key = new StandaloneModelKey<BlockStateModelPart>(() -> path);
        PARTS.put(path, key);
        return key;
    }

    static void register(ModelEvent.RegisterStandalone event) {
        PARTS.forEach((path, key) -> event.register(key, SimpleUnbakedStandaloneModel.simpleModelWrapper(Armory.id(path))));
    }

    public static EmplacementModel of(Kind kind, @Nullable Identifier itemModel) {
        return kind == Kind.TYPE92_INFANTRY_GUN && EmplacementBlockEntity.BALU_MODEL.equals(itemModel)
                ? CAPTURED : MODELS.get(kind);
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
            double center = rig.center() / 16;
            poses.pushPose();
            poses.translate(center, 0, center);
            poses.rotateDegrees(Axis.YP, 180 - facing.toYRot());
            poses.translate(-center, 0, -center);
            draw.accept(poses, models.getStandaloneModel(model.base));
            poses.translate(center, rig.y() / 16, rig.z() / 16);
            poses.rotateDegrees(Axis.YP, yaw);
            poses.pushPose();
            poses.translate(-center, -rig.y() / 16, -rig.z() / 16);
            draw.accept(poses, models.getStandaloneModel(model.yaw));
            poses.popPose();
            poses.rotateDegrees(Axis.XP, pitch);
            poses.translate(-center, -rig.y() / 16, -rig.z() / 16);
            poses.pushPose();
            poses.translate(0, kick * rig.delta().y / 16, kick * rig.delta().z / 16);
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
