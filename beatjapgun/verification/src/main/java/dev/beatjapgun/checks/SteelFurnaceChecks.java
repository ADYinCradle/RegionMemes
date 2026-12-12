package dev.beatjapgun.checks;

import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.industry.SteelFurnaceBlock;
import dev.beatjapgun.industry.SteelFurnaceBlockEntity;
import dev.beatjapgun.power.PoweredMachineBlock;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.Registries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.tags.TagKey;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.HopperBlock;
import net.minecraft.world.level.block.entity.HopperBlockEntity;

final class SteelFurnaceChecks {
    static void smelts(GameTestHelper test) {
        var pos = new BlockPos(1, 2, 1);
        test.setBlock(pos, SteelFurnaceBlock.BLOCK.get());
        test.setBlock(pos.above(), Blocks.HOPPER.defaultBlockState().setValue(HopperBlock.FACING, Direction.DOWN));
        test.setBlock(pos.east(), Blocks.HOPPER.defaultBlockState().setValue(HopperBlock.FACING, Direction.WEST));
        test.setBlock(pos.below(), Blocks.HOPPER.defaultBlockState().setValue(HopperBlock.FACING, Direction.DOWN));
        var top = test.getBlockEntity(pos.above(), HopperBlockEntity.class);
        var side = test.getBlockEntity(pos.east(), HopperBlockEntity.class);
        var bottom = test.getBlockEntity(pos.below(), HopperBlockEntity.class);
        var furnace = test.getBlockEntity(pos, SteelFurnaceBlockEntity.class);
        var coal = new ItemStack(Items.COAL);
        test.assertTrue(!furnace.canPlaceItemThroughFace(SteelFurnaceBlockEntity.FUEL, coal, Direction.UP)
                && furnace.canPlaceItemThroughFace(SteelFurnaceBlockEntity.FUEL, coal, Direction.EAST)
                && !furnace.canPlaceItemThroughFace(SteelFurnaceBlockEntity.INPUT_LEFT, coal, Direction.EAST),
                "Coal from the top is material and coal from the side is fuel");
        top.setItem(0, new ItemStack(Items.COAL));
        top.setItem(1, new ItemStack(Items.IRON_INGOT));
        side.setItem(0, new ItemStack(Items.OAK_PLANKS));

        test.runAtTickTime(100, () -> {
            var state = test.getBlockState(pos);
            int signal = state.getAnalogOutputSignal(test.getLevel(), test.absolutePos(pos), Direction.NORTH);
            test.assertTrue(state.getValue(SteelFurnaceBlock.LIT) && furnace.isWorking() && signal > 0 && signal < 15,
                    "A working furnace is lit and emits a partial progress signal");
            test.assertTrue(bottom.isEmpty(), "The steel needs the full smelting time");
            var level = test.getLevel();
            var saved = furnace.saveWithoutMetadata(level.registryAccess());
            PoweredMachineBlock.setDamaged(level, furnace.getBlockPos(), true);
            test.runAfterDelay(5, () -> {
                test.assertTrue(!furnace.isWorking() && test.getBlockState(pos) == state.setValue(PoweredMachineBlock.DAMAGED, true)
                        && saved.equals(furnace.saveWithoutMetadata(level.registryAccess())),
                        "The damaged furnace keeps its facing, heat, fuel, inventory and progress");
                PoweredMachineBlock.setDamaged(level, furnace.getBlockPos(), false);
            });
        });

        test.succeedWhen(() -> {
            test.assertTrue(bottom.countItem(Armory.STEEL_INGOT.get()) == 1,
                    "The bottom hopper receives one steel ingot");
            test.assertTrue(top.isEmpty() && side.isEmpty() && furnace.isEmpty(),
                    "The input and fuel hoppers feed the furnace, and the batch consumes its materials");
            test.assertTrue(test.getBlockState(pos).getAnalogOutputSignal(test.getLevel(), test.absolutePos(pos), Direction.NORTH) == 0,
                    "The comparator returns to zero after the batch");
        });
    }

    static void noZinc(GameTestHelper test) {
        var level = test.getLevel();
        var zinc = TagKey.create(Registries.ITEM, Identifier.fromNamespaceAndPath("c", "ingots/zinc"));
        test.assertTrue(level.registryAccess().lookupOrThrow(Registries.ITEM).get(zinc).filter(tag -> tag.size() > 0).isEmpty(),
                "The base test installation has no zinc ingots");
        var brass = ResourceKey.create(Registries.RECIPE, Armory.id("steel_smelting/brass_ingot"));
        var steel = ResourceKey.create(Registries.RECIPE, Armory.id("steel_smelting/steel_ingot"));
        test.assertTrue(level.recipeAccess().byKey(brass).isEmpty() && level.recipeAccess().byKey(steel).isPresent(),
                "Recipe loading skips brass without zinc and retains steel");
        test.succeed();
    }
}
