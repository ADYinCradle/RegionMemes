package dev.beatjapgun.checks;

import com.mojang.blaze3d.vertex.PoseStack;
import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.emplaced.client.EmplacementClient.Preview;
import dev.beatjapgun.emplaced.client.EmplacementModel;
import dev.beatjapgun.emplaced.client.EmplacementModel.Pose;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.CompletableFuture;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.block.dispatch.BlockStateModelPart;
import net.minecraft.client.renderer.item.ItemStackRenderState;
import net.minecraft.client.renderer.item.MissingItemModel;
import net.minecraft.client.renderer.texture.MissingTextureAtlasSprite;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.util.LightCoordsUtil;
import net.minecraft.util.RandomSource;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.ItemStack;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.SubmitCustomGeometryEvent;
import org.joml.Matrix4f;
import org.joml.Vector3f;

@EventBusSubscriber(modid = "beatjapgun_checks", value = Dist.CLIENT)
public final class EmplacementModelChecks {
    private static final String INFANTRY = "type92_infantry_gun", BALU = INFANTRY + "_balu", DRUM = "barrel_projector";
    private static final EmplacementModel STANDARD = EmplacementModel.of(INFANTRY, Armory.id(INFANTRY));
    private static final EmplacementModel CAPTURED = EmplacementModel.of(INFANTRY, Armory.id(BALU));
    private static final EmplacementModel PROJECTOR = EmplacementModel.of(DRUM, null);
    private static final Pose LOADED = PROJECTOR.pose(Direction.EAST, -38, 8, true, 10, 20);
    private static final Pose LIFTED = PROJECTOR.pose(Direction.EAST, -38, 8, false, 2.7F, 20);
    private static final Pose EMPTY = PROJECTOR.pose(Direction.EAST, -38, 8, false, 5, 20);
    private static CompletableFuture<Void> reload;
    private static BlockStateModelPart original;
    private static List<Sample> samples = List.of();
    private static List<Preview> ghosts = List.of();

    private record Layer(Matrix4f transform, BlockStateModelPart part) {}
    private record Sample(BlockPos pos, Pose pose) {}

    private static List<Layer> layers(Pose pose) {
        var layers = new ArrayList<Layer>();
        pose.forEachPart(new PoseStack(), (stack, part) -> layers.add(new Layer(new Matrix4f(stack.last().pose()), part)));
        return layers;
    }

    static boolean reloaded(Minecraft client) {
        if (reload == null) {
            original = layers(LOADED).getFirst().part;
            reload = client.reloadResourcePacks();
            return false;
        }
        if (!reload.isDone()) return false;
        reload.join();
        if (layers(LOADED).getFirst().part == original) throw new AssertionError("Stale placement model after reload");
        original = null;
        return true;
    }

    static void verify(Minecraft client) {
        var missing = MissingTextureAtlasSprite.getLocation();
        for (var id : List.of("maxim_type24", "type92_hmg", "mortar_82", "type89_discharger", DRUM, INFANTRY, BALU,
                "type41_mountain_gun", "bofors_75mm_mountain_gun", "type94_37mm_at_gun", "pak36",
                "type96_150mm_howitzer", "sfh18")) {
            var item = client.getModelManager().getItemModel(Armory.id(id));
            if (item instanceof MissingItemModel) throw new AssertionError("Missing " + id);
            var icon = new ItemStackRenderState();
            item.update(icon, ItemStack.EMPTY, client.getItemModelResolver(), ItemDisplayContext.GUI, client.level, client.player, 0);
            var material = icon.pickParticleMaterial(RandomSource.create(0));
            if (material == null || material.sprite().contents().name().equals(missing))
                throw new AssertionError("Missing item texture " + id);

            var model = id.equals(BALU) ? CAPTURED : EmplacementModel.of(id, Armory.id(id));
            var parts = layers(model.rest(Direction.NORTH, true));
            if (parts.size() != (id.equals(DRUM) ? 4 : 3)) throw new AssertionError("Layer count " + id);
            for (var layer : parts) {
                var quads = layer.part.getQuads(null);
                if (!layer.transform.equals(new Matrix4f(), .00001F) || quads.isEmpty())
                    throw new AssertionError("Misaligned or empty north-facing layer " + id);
                for (var quad : quads) {
                    var sprite = quad.materialInfo().sprite().contents().name();
                    if (sprite.equals(missing) || (id.startsWith(INFANTRY) && !sprite.equals(Armory.id("block/emplaced/" + id))))
                        throw new AssertionError("Unexpected sprite " + sprite + " for " + id);
                }
            }
        }
        var normal = layers(STANDARD.pose(Direction.NORTH, -22, 12, false, 0, 20));
        var captured = layers(CAPTURED.pose(Direction.NORTH, -22, 12, false, 0, 20));
        var pivot = new Vector3f(.5F, 9.8F / 16, -1.8F / 16);
        if (!normal.getFirst().transform.equals(new Matrix4f(), .00001F)
                || normal.get(1).transform.transformPosition(new Vector3f(pivot)).distance(pivot) > .00001F
                || Math.abs(normal.get(2).transform.transformPosition(new Vector3f(pivot)).distance(pivot) - .64F / 16) > .00001F
                || !normal.stream().map(Layer::transform).toList().equals(captured.stream().map(Layer::transform).toList()))
            throw new AssertionError("Infantry skin changed pivot, kick or layer alignment");

        var loaded = layers(LOADED);
        var lifted = layers(LIFTED);
        var empty = layers(EMPTY);
        var east = loaded.getFirst().transform.transformPosition(1, 0, 0, new Vector3f());
        var start = loaded.getLast().transform.getTranslation(new Vector3f());
        var travel = lifted.getLast().transform.getTranslation(new Vector3f()).sub(start);
        if (east.distance(2, 0, 1) > .00001F || lifted.size() != 4 || empty.size() != 3
                || travel.y <= 0 || Math.abs(travel.length() - .9F * 11.5F / 16) > .00001F
                || !empty.equals(loaded.subList(0, 3)))
            throw new AssertionError("2x2 facing, independent lift or return to empty pose");
    }

    static void show(String view, BlockPos origin) {
        hide();
        switch (view) {
            case "skins" -> samples = List.of(new Sample(origin.west(), STANDARD.pose(Direction.EAST, -22, 12, false, 0, 20)),
                    new Sample(origin.east(2), CAPTURED.pose(Direction.EAST, -22, 12, false, 0, 20)));
            case "payload" -> samples = List.of(new Sample(origin.west(2), LOADED), new Sample(origin, LIFTED),
                    new Sample(origin.east(2), EMPTY));
            case "ghosts" -> {
                var pose = CAPTURED.rest(Direction.EAST, false);
                ghosts = List.of(new Preview(origin.west(), true, pose), new Preview(origin.east(2), false, pose));
            }
            default -> throw new AssertionError(view);
        }
    }

    static void hide() {
        samples = List.of();
        ghosts = List.of();
    }

    @SubscribeEvent public static void submit(SubmitCustomGeometryEvent event) {
        var camera = event.getLevelRenderState().cameraRenderState.pos;
        var poses = event.getPoseStack();
        var submits = event.getSubmitNodeCollector();
        for (var ghost : ghosts) ghost.submit(poses, submits, camera);
        for (var sample : samples) {
            var pos = sample.pos;
            poses.pushPose();
            poses.translate(pos.getX() - camera.x, pos.getY() - camera.y, pos.getZ() - camera.z);
            sample.pose.submit(poses, submits, LightCoordsUtil.FULL_BRIGHT, -1);
            poses.popPose();
        }
    }
}
