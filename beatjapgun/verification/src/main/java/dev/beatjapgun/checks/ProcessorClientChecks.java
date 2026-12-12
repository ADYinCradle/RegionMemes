package dev.beatjapgun.checks;

import dev.beatjapgun.armor.PlateTier;
import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.power.processor.ProcessorBlock;
import dev.beatjapgun.power.processor.ProcessorBlockEntity;
import dev.beatjapgun.power.processor.ProcessorKind;
import dev.beatjapgun.power.processor.client.ProcessorScreen;
import java.util.List;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.item.MissingItemModel;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.data.AtlasIds;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.neoforged.neoforge.registries.DeferredBlock;

final class ProcessorClientChecks {
    private record Sample(DeferredBlock<ProcessorBlock> block, ItemStack output, ItemStack... inputs) {}
    private static final List<Sample> SAMPLES = List.of(
            new Sample(ProcessorBlock.ARC_FURNACE, new ItemStack(BuiltInRegistries.ITEM.getValue(Armory.id("rubber")), 2),
                    new ItemStack(Items.DRIED_KELP, 4), new ItemStack(Items.COAL)),
            new Sample(ProcessorBlock.PLATE_PRESS, new ItemStack(PlateTier.STEEL.plate()),
                    Armory.STEEL_INGOT.toStack(2), new ItemStack(Items.COAL, 2), new ItemStack(Items.LEATHER)),
            new Sample(ProcessorBlock.VEHICLE_PART_PRESS, new ItemStack(BuiltInRegistries.ITEM.getValue(Armory.id("engine"))),
                    Armory.STEEL_INGOT.toStack(6), new ItemStack(Items.COPPER_INGOT, 2), new ItemStack(Items.REDSTONE)),
            new Sample(ProcessorBlock.OIL_REFINERY, new ItemStack(BuiltInRegistries.ITEM.getValue(Armory.id("diesel_bucket"))),
                    new ItemStack(Items.WHEAT_SEEDS, 10), new ItemStack(Items.WHEAT_SEEDS, 6), new ItemStack(Items.WATER_BUCKET)));
    private static int index, frames;
    private static boolean finished;

    static void open(Minecraft client) {
        var sample = SAMPLES.get(index);
        var id = sample.block.getId();
        var models = client.getModelManager();
        var blocks = models.getBlockStateModelSet();
        if (models.getItemModel(id) instanceof MissingItemModel) throw new AssertionError("Missing " + id);
        for (var state : sample.block.get().getStateDefinition().getPossibleStates()) {
            if (blocks.get(state) == blocks.missingModel()) throw new AssertionError("Missing " + state);
        }
        var path = "container/" + id.getPath();
        if (client.getResourceManager().getResource(Armory.id("textures/gui/" + path + ".png")).isEmpty())
            throw new AssertionError("Missing panel for " + id);
        var atlas = client.getAtlasManager().getAtlasOrThrow(AtlasIds.GUI);
        var sprites = sample.block == ProcessorBlock.OIL_REFINERY
                ? List.of("burn_progress", "energy_fill", "oil_fill", "water_bucket_slot") : List.of("burn_progress", "energy_fill");
        for (var sprite : sprites) {
            if (atlas.getSprite(Armory.id(path + "/" + sprite)) == atlas.missingSprite())
                throw new AssertionError("Missing " + sprite + " for " + id);
        }

        var uuid = client.player.getUUID();
        var server = client.getSingleplayerServer();
        var pos = client.player.blockPosition().offset(index - 2, 0, 3);
        server.execute(() -> {
            var player = server.getPlayerList().getPlayer(uuid);
            var level = player.level();
            level.setBlockAndUpdate(pos, sample.block.get().defaultBlockState());
            var machine = (ProcessorBlockEntity) level.getBlockEntity(pos);
            ProcessorChecks.charge(machine, machine.kind.capacity);
            for (int i = 0; i < sample.inputs.length; i++) machine.setItem(i, sample.inputs[i].copy());
            player.openMenu(machine);
        });
    }

    static boolean ready(Minecraft client) {
        if (!(client.gui.screen() instanceof ProcessorScreen screen)) return false;
        var sample = SAMPLES.get(index);
        var menu = screen.getMenu();
        var kind = menu.kind;
        if (!kind.id.equals(sample.block.getId().getPath())) return false;
        var output = menu.getSlot(kind.output);
        if (finished ? !output.hasItem() : menu.progress() < kind.ticks / 2) return false;
        if (++frames < 3) return false;
        int paid = finished ? kind.ticks : menu.progress();
        if (menu.energy() != kind.capacity - paid * kind.fePerTick || finished && menu.progress() != 0
                || menu.oil() != (finished && kind == ProcessorKind.OIL_REFINERY ? 1000 : 0))
            throw new AssertionError("Unsynced gauges on " + kind);
        if (output.mayPlace(sample.inputs[0]) || !ItemStack.matches(output.getItem(), finished ? sample.output : ItemStack.EMPTY))
            throw new AssertionError("Wrong result on " + kind);
        for (int i = 0; i < sample.inputs.length; i++) {
            if (!ItemStack.matches(menu.getSlot(i).getItem(), finished ? ItemStack.EMPTY : sample.inputs[i]))
                throw new AssertionError("Wrong input " + i + " on " + kind);
        }
        return true;
    }

    static String pictureName() {
        return SAMPLES.get(index).block.getId().getPath() + (finished ? "-result.png" : "-working.png");
    }

    static boolean advance(Minecraft client) {
        frames = 0;
        finished = !finished;
        if (!finished) {
            if (++index == SAMPLES.size()) return false;
            open(client);
        }
        return true;
    }
}
