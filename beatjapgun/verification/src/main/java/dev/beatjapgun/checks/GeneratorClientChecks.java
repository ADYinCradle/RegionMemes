package dev.beatjapgun.checks;

import com.mojang.blaze3d.vertex.BufferBuilder;
import com.mojang.blaze3d.vertex.ByteBufferBuilder;
import com.mojang.blaze3d.vertex.PoseStack;
import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.power.PoweredMachineBlock;
import dev.beatjapgun.power.generator.AmbientGeneratorBlockEntity;
import dev.beatjapgun.power.generator.FuelGeneratorBlockEntity;
import dev.beatjapgun.power.generator.GeneratorBlock;
import dev.beatjapgun.power.generator.GeneratorKind;
import dev.beatjapgun.power.generator.client.GeneratorScreen;
import java.util.List;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.client.renderer.SubmitNodeStorage;
import net.minecraft.client.renderer.item.MissingItemModel;
import net.minecraft.client.renderer.rendertype.RenderType;
import net.minecraft.client.renderer.state.level.CameraRenderState;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.data.AtlasIds;
import net.minecraft.server.commands.FillBiomeCommand;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.biome.Biomes;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.LiquidBlock;

final class GeneratorClientChecks {
    private static BlockPos wheel, wind;

    static void openFuel(Minecraft client) {
        var models = client.getModelManager();
        var blocks = models.getBlockStateModelSet();
        for (var block : List.of(GeneratorBlock.STEAM, GeneratorBlock.CHARCOAL, GeneratorBlock.DIESEL,
                GeneratorBlock.WATER_WHEEL, GeneratorBlock.WIND)) {
            if (models.getItemModel(block.getId()) instanceof MissingItemModel) throw new AssertionError("Missing " + block.getId());
            for (var state : block.get().getStateDefinition().getPossibleStates()) {
                if (blocks.get(state) == blocks.missingModel()) throw new AssertionError("Missing " + state);
            }
        }
        var gui = client.getAtlasManager().getAtlasOrThrow(AtlasIds.GUI);
        for (var sprite : List.of("fuel_generator/lit_progress", "fuel_generator/energy_fill", "fuel_generator/water_track",
                "fuel_generator/water_fill", "fuel_generator/empty_bucket_slot", "ambient_generator/energy_fill")) {
            if (gui.getSprite(Armory.id("container/" + sprite)) == gui.missingSprite())
                throw new AssertionError("Missing gauge " + sprite);
        }
        for (var texture : List.of("entity/water_wheel", "entity/wind_turbine_blades",
                "gui/container/fuel_generator", "gui/container/ambient_generator")) {
            if (client.getResourceManager().getResource(Armory.id("textures/" + texture + ".png")).isEmpty())
                throw new AssertionError("Missing generator texture " + texture);
        }

        var id = client.player.getUUID();
        var server = client.getSingleplayerServer();
        wheel = client.player.blockPosition().offset(3, 1, 0);
        wind = wheel.atY(80);
        server.execute(() -> {
            var player = server.getPlayerList().getPlayer(id);
            var level = player.level();
            var diesel = player.blockPosition().north(2);
            level.setBlockAndUpdate(diesel, GeneratorBlock.DIESEL.get().defaultBlockState());
            var machine = (FuelGeneratorBlockEntity) level.getBlockEntity(diesel);
            machine.setItem(0, new ItemStack(BuiltInRegistries.ITEM.getValue(Armory.id("diesel_bucket"))));
            player.openMenu(machine);

            level.setBlockAndUpdate(wheel, GeneratorBlock.WATER_WHEEL.get().defaultBlockState()
                    .setValue(PoweredMachineBlock.FACING, Direction.EAST));
            for (var pos : List.of(wheel.east(), wheel.east(2))) {
                for (var wall : List.of(pos.below(), pos.north(), pos.south()))
                    level.setBlockAndUpdate(wall, Blocks.STONE.defaultBlockState());
            }
            level.setBlockAndUpdate(wheel.east(3), Blocks.STONE.defaultBlockState());
            level.setBlockAndUpdate(wheel.east(2), Blocks.WATER.defaultBlockState());
            level.setBlockAndUpdate(wheel.east(), Blocks.WATER.defaultBlockState().setValue(LiquidBlock.LEVEL, 1));

            // The flat test world is desert. Use a small rainy biome around the high rotor.
            FillBiomeCommand.fill(level, wind.offset(-5, -5, -5), wind.offset(5, 5, 5),
                    level.registryAccess().lookupOrThrow(Registries.BIOME).getOrThrow(Biomes.PLAINS));
            level.setBlockAndUpdate(wind, GeneratorBlock.WIND.get().defaultBlockState());
            var low = wind.atY(40);
            for (var side : Direction.Plane.HORIZONTAL)
                level.setBlockAndUpdate(low.relative(side), Blocks.STONE.defaultBlockState());
            level.setBlockAndUpdate(low, GeneratorBlock.WIND.get().defaultBlockState());
        });
    }

    static boolean fuelReady(Minecraft client) {
        if (!(client.gui.screen() instanceof GeneratorScreen screen) || screen.getMenu().energy() < 1800
                || !(client.level.getBlockEntity(wind) instanceof AmbientGeneratorBlockEntity high) || high.rate() == 0
                || !(client.level.getBlockEntity(wind.atY(40)) instanceof AmbientGeneratorBlockEntity low) || low.rate() == 0)
            return false;
        var menu = screen.getMenu();
        if (menu.kind != GeneratorKind.DIESEL || menu.fuelTicks() <= 0 || !menu.getSlot(1).getItem().is(Items.BUCKET)
                || menu.getSlot(1).mayPlace(new ItemStack(Items.BUCKET))) throw new AssertionError("Diesel menu or bucket slot");
        if (high.rate() != 28 || low.rate() != 15) throw new AssertionError("Unexpected wind rates " + high.rate() + ", " + low.rate());
        return true;
    }

    static void openAmbient(Minecraft client) {
        var id = client.player.getUUID();
        var server = client.getSingleplayerServer();
        server.execute(() -> {
            var player = server.getPlayerList().getPlayer(id);
            var level = player.level();
            level.setRainLevel(1);
            player.openMenu(level.getBlockState(wheel).getMenuProvider(level, wheel));
        });
    }

    static boolean ambientReady(Minecraft client) {
        if (!(client.gui.screen() instanceof GeneratorScreen screen) || screen.getMenu().kind != GeneratorKind.WATER_WHEEL
                || screen.getMenu().energy() == 0 || !(client.level.getBlockEntity(wind) instanceof AmbientGeneratorBlockEntity high)
                || high.rate() != 35) return false;
        if (screen.getMenu().efficiency() != 50 || screen.getMenu().generated() != 15)
            throw new AssertionError("The water wheel must show 50% and +15 FE/t for one flowing cell");
        for (var pos : List.of(wheel, wind)) {
            var machine = (AmbientGeneratorBlockEntity) client.level.getBlockEntity(pos);
            if (draw(client, machine, 0) == draw(client, machine, .5F))
                throw new AssertionError("Static rotor on " + machine.kind);
        }
        var server = client.getSingleplayerServer();
        server.execute(() -> server.overworld().setRainLevel(0));
        return true;
    }

    private static int draw(Minecraft client, AmbientGeneratorBlockEntity machine, float partial) {
        var renderer = client.getBlockEntityRenderDispatcher().getRenderer(machine);
        if (renderer == null || !renderer.shouldRenderOffScreen()) throw new AssertionError("Missing generator renderer");
        var pos = machine.getBlockPos();
        var bounds = renderer.getRenderBoundingBox(machine);
        var state = renderer.createRenderState();
        renderer.extractRenderState(machine, state, partial, client.player.getEyePosition(), null);
        var submits = new SubmitNodeStorage() {
            private int positions;

            @Override public void submitCustomGeometry(PoseStack poses, RenderType type,
                    SubmitNodeCollector.CustomGeometryRenderer geometry) {
                try (var buffer = new ByteBufferBuilder(65536)) {
                    var vertices = new BufferBuilder(buffer, type.primitiveTopology(), type.format());
                    geometry.render(poses.last(), vertices);
                    try (var mesh = vertices.buildOrThrow()) {
                        var bytes = mesh.vertexBuffer();
                        boolean extendsOutside = false;
                        for (int i = 0; i < mesh.drawState().vertexCount(); i++) {
                            int offset = i * type.format().getVertexSize();
                            float x = bytes.getFloat(offset), y = bytes.getFloat(offset + 4), z = bytes.getFloat(offset + 8);
                            if (!bounds.contains(pos.getX() + x, pos.getY() + y, pos.getZ() + z))
                                throw new AssertionError("Rotor outside render bounds " + machine.kind);
                            if (y < 0 || y > 1) extendsOutside = true;
                            positions = 31 * positions + Float.hashCode(y);
                        }
                        if (!extendsOutside) throw new AssertionError("Rotor does not extend beyond its core");
                    }
                }
            }
        };
        renderer.submit(state, new PoseStack(), submits, new CameraRenderState());
        return submits.positions;
    }
}
