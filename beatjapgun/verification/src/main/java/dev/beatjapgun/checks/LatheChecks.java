package dev.beatjapgun.checks;

import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.armory.WeaponBody;
import dev.beatjapgun.industry.LatheBlockEntity;
import dev.beatjapgun.industry.LatheMenu;
import dev.beatjapgun.industry.MachineLathe;
import dev.beatjapgun.power.BatteryBoxBlock;
import dev.beatjapgun.power.BatteryBoxBlockEntity;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.util.ProblemReporter;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.HopperBlock;
import net.minecraft.world.level.block.entity.HopperBlockEntity;
import net.minecraft.world.level.storage.TagValueInput;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.capabilities.Capabilities;
import net.neoforged.neoforge.transfer.transaction.Transaction;

import static dev.beatjapgun.industry.LatheBlockEntity.*;

final class LatheChecks {
    private static final BlockPos LATHE = new BlockPos(1, 2, 1);

    static void barrel(GameTestHelper test) {
        var lathe = place(test);
        var menu = select(test, lathe, "gun_barrel");
        var level = test.getLevel();
        var pos = lathe.getBlockPos();
        var side = test.getAbsoluteDirection(Direction.WEST);
        hopper(test, pos.above(), Direction.DOWN).setItem(0, Armory.STEEL_INGOT.toStack(2));
        hopper(test, pos.relative(side), side.getOpposite()).setItem(0, new ItemStack(Items.COAL));
        var power = pos.relative(test.getAbsoluteDirection(Direction.NORTH));
        test.runAtTickTime(32, () -> {
            test.assertBlockProperty(LATHE, MachineLathe.ACTIVE, true);
            test.assertValueEqual(0, comparator(test, lathe), "Inputs don't affect the comparator");
            int progress = menu.progress();
            level.setBlockAndUpdate(power, Blocks.REDSTONE_BLOCK.defaultBlockState());
            test.runAtTickTime(60, () -> {
                test.assertBlockProperty(LATHE, MachineLathe.ACTIVE, false);
                test.assertValueEqual(progress, menu.progress(), "Redstone freezes work");
                var saved = lathe.saveWithoutMetadata(level.registryAccess());
                lathe.loadWithComponents(TagValueInput.create(ProblemReporter.DISCARDING, level.registryAccess(), saved));
                test.assertValueEqual(Armory.id("lathe/gun_barrel"), lathe.selectedRecipeId(), "Selection survives a save");
                level.setBlockAndUpdate(power, Blocks.AIR.defaultBlockState());
            });
        });
        test.runAtTickTime(160, () -> {
            test.assertTrue(lathe.getItem(OUTPUT).is(Armory.GUN_BARREL.get()) && lathe.getItem(OUTPUT).getCount() == 1,
                    "The selected recipe produces one gun barrel");
            test.assertValueEqual(1, comparator(test, lathe), "One barrel gives a minimal signal");
            hopper(test, pos.below(), Direction.DOWN);
        });
        test.runAtTickTime(275, () -> {
            var bottom = test.getBlockEntity(LATHE.below(), HopperBlockEntity.class);
            test.assertValueEqual(2, bottom.countItem(Armory.GUN_BARREL.get()), "Hoppers run two jobs from one selection");
            test.assertValueEqual(0, comparator(test, lathe), "Extraction clears the signal");
            test.succeed();
        });
    }

    static void power(GameTestHelper test) {
        var level = test.getLevel();
        var lathe = place(test);
        var menu = select(test, lathe, "gun_barrel");
        var pos = lathe.getBlockPos();
        test.setBlock(LATHE.east(), BatteryBoxBlock.BLOCK.get());
        var battery = test.getBlockEntity(LATHE.east(), BatteryBoxBlockEntity.class);
        var charge = new CompoundTag();
        charge.putInt("energy", 2000);
        battery.loadWithComponents(TagValueInput.create(ProblemReporter.DISCARDING, level.registryAccess(), charge));
        test.runAfterDelay(1, () -> {
            test.assertValueEqual(40, menu.energy(), "The grid supplies one lathe tick");
            lathe.setItem(INPUT, Armory.STEEL_INGOT.toStack(2));
            lathe.setItem(FUEL, new ItemStack(Items.COAL));
        });
        test.runAfterDelay(50, () -> {
            test.assertTrue(menu.progress() == 98 && lathe.getItem(OUTPUT).isEmpty()
                    && menu.energy() + battery.energyStorage().getAmountAsInt() == 40,
                    "After 49 electric ticks the last 40 FE and both inputs remain unspent");
        });
        test.runAfterDelay(51, () -> test.assertTrue(lathe.getItem(OUTPUT).getCount() == 1
                && lathe.getItem(INPUT).getCount() == 1 && lathe.getItem(FUEL).is(Items.COAL) && menu.energy() == 0,
                "Expected one result after 50 electric ticks at " + pos + ", progress=" + menu.progress()
                        + ", lathe FE=" + menu.energy() + ", battery FE=" + battery.energyStorage().getAmountAsInt()
                        + ", input=" + lathe.getItem(INPUT) + ", output=" + lathe.getItem(OUTPUT)
                        + ", fuel=" + lathe.getItem(FUEL) + ", ticking=" + level.shouldTickBlocksAt(pos)));
        test.runAfterDelay(52, () -> {
            var saved = lathe.saveWithoutMetadata(level.registryAccess());
            saved.remove("energy");
            saved.putString("CustomName", "Mill");
            lathe.loadWithComponents(TagValueInput.create(ProblemReporter.DISCARDING, level.registryAccess(), saved));
            int fuel = saved.getIntOr("fuel_ticks", 0);
            test.assertTrue(menu.progress() == 1 && fuel > 0 && lathe.getName().getString().equals("Mill"),
                    "A legacy save retains the first fuel tick and custom name");
            var energy = level.getCapability(Capabilities.Energy.BLOCK, pos, Direction.UP);
            try (var tx = Transaction.openRoot()) {
                test.assertValueEqual(40, energy.insert(40, tx), "The lathe accepts external FE");
                tx.commit();
            }
            test.setBlock(LATHE.north(), Blocks.REDSTONE_BLOCK);
            test.runAfterDelay(2, () -> {
                test.assertTrue(menu.progress() == 1 && menu.energy() == 40, "Redstone freezes both drives");
                test.setBlock(LATHE.north(), Blocks.AIR);
            });
            test.runAfterDelay(4, () -> {
                test.assertTrue(menu.progress() == 4 && menu.energy() == 0
                        && lathe.saveWithoutMetadata(level.registryAccess()).getIntOr("fuel_ticks", 0) == fuel - 1,
                        "One electric tick and one fuel tick add exactly three units of work");
                level.destroyBlock(pos, true);
                test.assertItemEntityCountIs(Armory.STEEL_INGOT.get(), LATHE, 1, 1);
                test.succeed();
            });
        });
    }

    static void blueprint(GameTestHelper test) {
        var lathe = place(test);
        var gun = WeaponBody.CZECH_ZB26.id();
        select(test, lathe, "gun_receiver_" + gun);
        lathe.setItem(INPUT, Armory.STEEL_INGOT.toStack(2));
        lathe.setItem(FUEL, new ItemStack(Items.CHARCOAL));
        lathe.setItem(BLUEPRINT, Armory.GUN_BLUEPRINT.toStack());
        test.runAtTickTime(105, () -> {
            test.assertTrue(lathe.getItem(OUTPUT).isEmpty(), "The MP18 blueprint cannot make a ZB-26 receiver");
            var blueprint = Armory.GUN_BLUEPRINT.toStack();
            blueprint.set(Armory.BLUEPRINT_GUN.get(), gun);
            lathe.setItem(BLUEPRINT, blueprint);
        });
        test.runAtTickTime(315, () -> {
            var receivers = lathe.getItem(OUTPUT);
            test.assertTrue(receivers.is(Armory.GUN_RECEIVER.get()) && receivers.getCount() == 2
                    && gun.equals(receivers.get(Armory.BLUEPRINT_GUN.get())), "Two model-specific receivers are made");
            var blueprint = lathe.getItem(BLUEPRINT);
            test.assertTrue(blueprint.is(Armory.GUN_BLUEPRINT.get()) && blueprint.getCount() == 1
                    && gun.equals(blueprint.get(Armory.BLUEPRINT_GUN.get())), "The same blueprint is reusable");
            test.succeed();
        });
    }

    static void template(GameTestHelper test) {
        var lathe = place(test);
        var menu = select(test, lathe, "copy_ordnance_upgrade_template");
        lathe.setItem(INPUT, Armory.STEEL_INGOT.toStack(8));
        lathe.setItem(FUEL, new ItemStack(Items.COAL));
        lathe.setItem(COPY_BASE, new ItemStack(Items.IRON_BLOCK, 2));
        var vanilla = new ItemStack(Items.NETHERITE_UPGRADE_SMITHING_TEMPLATE);
        test.assertFalse(menu.getSlot(TEMPLATE).mayPlace(vanilla), "The template slot refuses vanilla templates");
        lathe.setItem(TEMPLATE, vanilla);
        test.runAtTickTime(105, () -> {
            test.assertTrue(lathe.getItem(OUTPUT).isEmpty(), "A vanilla template can't be copied even if present");
            lathe.setItem(TEMPLATE, Armory.ORDNANCE_UPGRADE_TEMPLATE.toStack());
        });
        test.runAtTickTime(215, () -> {
            var output = lathe.getItem(OUTPUT);
            test.assertTrue(output.is(Armory.ORDNANCE_UPGRADE_TEMPLATE.get()) && output.getCount() == 2,
                    "The ordnance template makes two copies");
            test.assertTrue(lathe.getItem(INPUT).getCount() == 1 && lathe.getItem(COPY_BASE).getCount() == 1
                    && lathe.getItem(TEMPLATE).isEmpty(), "Copying consumes seven steel, one iron block and one template");
            test.succeed();
        });
    }

    private static LatheBlockEntity place(GameTestHelper test) {
        test.setBlock(LATHE, MachineLathe.BLOCK.get());
        return test.getBlockEntity(LATHE, LatheBlockEntity.class);
    }

    private static LatheMenu select(GameTestHelper test, LatheBlockEntity lathe, String recipe) {
        Player player = test.makeMockPlayer(GameType.SURVIVAL);
        player.setPos(Vec3.atCenterOf(lathe.getBlockPos()));
        var menu = (LatheMenu) lathe.createMenu(1, player.getInventory(), player);
        var id = Armory.id("lathe/" + recipe);
        for (int i = 0; i < menu.recipes().size(); i++) {
            if (menu.recipes().get(i).id().equals(id)) {
                test.assertTrue(menu.clickMenuButton(player, i), "The menu selects " + id);
                return menu;
            }
        }
        throw test.assertionException("Missing lathe recipe " + id);
    }

    private static HopperBlockEntity hopper(GameTestHelper test, BlockPos absolute, Direction facing) {
        var level = test.getLevel();
        level.setBlockAndUpdate(absolute, Blocks.HOPPER.defaultBlockState().setValue(HopperBlock.FACING, facing));
        return (HopperBlockEntity) level.getBlockEntity(absolute);
    }

    private static int comparator(GameTestHelper test, LatheBlockEntity lathe) {
        return lathe.getBlockState().getAnalogOutputSignal(test.getLevel(), lathe.getBlockPos(), Direction.NORTH);
    }
}
