package dev.beatjapgun.checks;

import com.mojang.blaze3d.vertex.PoseStack;
import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.emplaced.EmplacementConfig.Kind;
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
import net.minecraft.core.Direction;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.Identifier;
import net.minecraft.util.RandomSource;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.ItemStack;
import org.joml.Matrix4f;
import org.joml.Vector3f;

final class EmplacementModelChecks {
    private static final String INFANTRY = "type92_infantry_gun", BALU = INFANTRY + "_balu";
    private static final EmplacementModel STANDARD = EmplacementModel.of(Kind.TYPE92_INFANTRY_GUN, Armory.id(INFANTRY));
    private static final EmplacementModel CAPTURED = EmplacementModel.of(Kind.TYPE92_INFANTRY_GUN, Armory.id(BALU));
    private static final EmplacementModel PROJECTOR = EmplacementModel.of(Kind.BARREL_PROJECTOR, null);
    private static final Pose LOADED = PROJECTOR.pose(Direction.EAST, -38, 8, true, 10, 20);
    private static final Pose LIFTED = PROJECTOR.pose(Direction.EAST, -38, 8, false, 2.7F, 20);
    private static final Pose EMPTY = PROJECTOR.pose(Direction.EAST, -38, 8, false, 5, 20);
    private static CompletableFuture<Void> reload;
    private static BlockStateModelPart original;

    private record Layer(Matrix4f transform, BlockStateModelPart part) {}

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
        var states = client.getModelManager().getBlockStateModelSet();
        for (var kind : Kind.values()) {
            var block = BuiltInRegistries.BLOCK.getValue(Armory.id(kind.id()));
            for (var state : block.getStateDefinition().getPossibleStates())
                if (states.get(state) == states.missingModel()) throw new AssertionError("Missing " + state);
            checkAppearance(client, kind, kind.id(), missing);
        }
        checkAppearance(client, Kind.TYPE92_INFANTRY_GUN, BALU, missing);
        checkMotion();
    }

    private static void checkAppearance(Minecraft client, Kind kind, String id, Identifier missing) {
        var item = client.getModelManager().getItemModel(Armory.id(id));
        if (item instanceof MissingItemModel) throw new AssertionError("Missing " + id);
        var icon = new ItemStackRenderState();
        item.update(icon, ItemStack.EMPTY, client.getItemModelResolver(), ItemDisplayContext.GUI, client.level, client.player, 0);
        var material = icon.pickParticleMaterial(RandomSource.create(0));
        if (material == null || material.sprite().contents().name().equals(missing))
            throw new AssertionError("Missing item texture " + id);

        var model = EmplacementModel.of(kind, Armory.id(id));
        var parts = layers(model.rest(Direction.NORTH, true));
        if (parts.size() != (kind == Kind.BARREL_PROJECTOR ? 4 : 3)) throw new AssertionError("Layer count " + id);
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

    private static void checkMotion() {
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
}
