package dev.beatjapgun.checks;

import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.industry.AmmoPressBlock;
import dev.beatjapgun.industry.AmmoPressBlockEntity;
import dev.beatjapgun.industry.AmmoPressMenu;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.util.ProblemReporter;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.storage.TagValueInput;
import net.minecraft.world.phys.Vec3;
import java.util.List;

final class AmmoPressChecks {
    private static final BlockPos PRESS = new BlockPos(1, 1, 1);

    private static AmmoPressBlockEntity loadPress(GameTestHelper test, int batches) {
        test.setBlock(PRESS, AmmoPressBlock.BLOCK.get());
        var press = test.getBlockEntity(PRESS, AmmoPressBlockEntity.class);
        press.setItem(AmmoPressBlockEntity.CASES, new ItemStack(Armory.CARTRIDGE_CASE.get(), 16 * batches));
        press.setItem(AmmoPressBlockEntity.POWDER, new ItemStack(Items.GUNPOWDER, 3 * batches));
        press.setItem(AmmoPressBlockEntity.METAL, new ItemStack(Items.IRON_NUGGET, 2 * batches));
        return press;
    }

    static void redstone(GameTestHelper test) {
        var press = loadPress(test, 2);
        var output = Armory.RIFLE_AMMO.get();
        test.pulseRedstone(PRESS.east(), 2);
        var first = press.getItem(AmmoPressBlockEntity.OUTPUT);
        test.assertTrue(first.is(output) && first.getCount() == 16, "A rising edge produces 16 rifle rounds");
        test.assertBlockProperty(PRESS, AmmoPressBlock.PRESSED, true);
        var level = test.getLevel();
        var pos = test.absolutePos(PRESS);
        test.assertTrue(level.getBlockState(pos).getAnalogOutputSignal(level, pos, Direction.NORTH) == 4,
                "Comparator measures only the 16 rounds in the output slot");

        test.runAfterDelay(5, () -> test.pulseRedstone(PRESS.east(), 20));
        test.runAfterDelay(21, () -> {
            test.assertBlockProperty(PRESS, AmmoPressBlock.PRESSED, false);
            test.assertTrue(press.getItem(AmmoPressBlockEntity.OUTPUT).getCount() == 16,
                    "A pulse during cooldown is ignored even if it stays high");
        });
        test.runAfterDelay(27, () -> {
            test.pulseRedstone(PRESS.east(), 2);
            test.assertTrue(press.getItem(AmmoPressBlockEntity.OUTPUT).getCount() == 32,
                    "A new rising edge after cooldown produces another batch");
            test.succeed();
        });
    }

    static void ironFallback(GameTestHelper test) {
        var press = loadPress(test, 1);
        var player = test.makeMockPlayer(GameType.SURVIVAL);
        player.setPos(test.absoluteVec(Vec3.atCenterOf(PRESS)));
        var level = test.getLevel();
        var savedCalibers = List.of(
                List.of("rifle_ammo", "rifle_round", "ammo_792x57_mauser", "ammo_65x50_arisaka", "7.92", "6.5"),
                List.of("pistol_ammo", "pistol_round", "ammo_763_mauser", "ammo_8x22_nambu", "ammo_45_acp", "7.63", "8mm", "8 mm", ".45"));
        for (int i = 0; i < savedCalibers.size(); i++) {
            for (String saved : savedCalibers.get(i)) {
                var tag = new CompoundTag();
                tag.putString("caliber", saved);
                press.loadWithComponents(TagValueInput.create(ProblemReporter.DISCARDING, level.registryAccess(), tag));
                var loaded = (AmmoPressMenu) press.createMenu(1, player.getInventory(), player);
                test.assertTrue(loaded.selection() == i, "Saved caliber " + saved + " maps to charge type " + i);
            }
        }
        press = loadPress(test, 1);
        var firstMenu = press.createMenu(1, player.getInventory(), player);
        test.assertTrue(firstMenu instanceof AmmoPressMenu && firstMenu.clickMenuButton(player, 0)
                && firstMenu.clickMenuButton(player, 1), "The menu selects rifle and pistol rounds");

        var menu = press.createMenu(2, player.getInventory(), player);
        test.assertTrue(menu != null && menu.clickMenuButton(player, AmmoPressMenu.PRESS),
                "The reopened menu can press with two vanilla iron nuggets");
        var output = press.getItem(AmmoPressBlockEntity.OUTPUT);
        test.assertTrue(output.is(Armory.PISTOL_AMMO.get()) && output.getCount() == 32,
                "The selected pistol caliber is retained and yields 32 rounds");
        test.assertTrue(press.getItem(AmmoPressBlockEntity.CASES).isEmpty()
                        && press.getItem(AmmoPressBlockEntity.POWDER).isEmpty()
                        && press.getItem(AmmoPressBlockEntity.METAL).isEmpty(),
                "Pressing consumes 16 cases, 3 gunpowder and 2 iron nuggets");
        test.succeed();
    }
}
