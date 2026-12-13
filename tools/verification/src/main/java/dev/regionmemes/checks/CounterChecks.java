package dev.regionmemes.checks;

import com.mojang.authlib.GameProfile;
import dev.regionalmemes.RegionalMemes;
import dev.regionalmemes.cooking.CookingMenu;
import dev.regionalmemes.cooking.Kitchen;
import java.util.UUID;
import net.minecraft.core.BlockPos;
import net.minecraft.core.component.DataComponents;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.LayeredCauldronBlock;
import net.minecraft.world.level.block.entity.HopperBlockEntity;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.common.util.FakePlayer;

/** Two arms of a counter join at the mixing bowl. There is no direct path between utensils. */
final class CounterChecks {
    private static final BlockPos CORNER = new BlockPos(5, 2, 4);
    private static final BlockPos BOWL = CORNER.above(), POT = BOWL.west(2), BASKET = BOWL.south(2);
    private static final BlockPos FIRE = POT.below(2), BATH = BASKET.below(2);
    private final GameTestHelper test;
    private final FakePlayer cook;

    private CounterChecks(GameTestHelper test) {
        this.test = test;
        cook = new FakePlayer(test.getLevel(), new GameProfile(UUID.randomUUID(), "counter-check"));
        cook.setPos(Vec3.atCenterOf(test.absolutePos(CORNER.east())));
    }

    static void run(GameTestHelper test) {
        new CounterChecks(test).start();
    }

    private CookingMenu open(BlockPos pos) {
        var level = test.getLevel();
        var at = test.absolutePos(pos);
        var provider = level.getBlockState(at).getMenuProvider(level, at);
        test.assertTrue(provider != null, "Missing menu at " + pos);
        return (CookingMenu) provider.createMenu(1, cook.getInventory(), cook);
    }

    private void checkState(CookingMenu menu, BlockPos pos, int expected) {
        var tab = new CookingMenu.Tab(test.absolutePos(pos), test.getBlockState(pos).getBlock());
        int index = menu.tabs().indexOf(tab);
        test.assertTrue(index >= 0 && menu.stateAt(index) == expected, "Unexpected station status at " + pos);
    }

    private void buildCounter() {
        var counter = Kitchen.COUNTER.get();
        test.setBlock(CORNER, counter);
        test.setBlock(CORNER.west(), counter);
        test.setBlock(CORNER.south(), counter);
        test.setBlock(POT.below(), counter);
        test.setBlock(BASKET.below(), counter);
        var corner = test.getBlockState(CORNER);
        test.assertTrue(corner.getValue(BlockStateProperties.WEST) && corner.getValue(BlockStateProperties.SOUTH)
                && !corner.getValue(BlockStateProperties.EAST) && !corner.getValue(BlockStateProperties.NORTH),
                "L-shaped counter has the wrong joined edges");
        test.assertTrue(corner.getMenuProvider(test.getLevel(), test.absolutePos(CORNER)) == null,
                "Empty counter created a menu without a utensil");
        test.setBlock(BOWL, Kitchen.BOWL.get());
        test.assertTrue(!open(CORNER).assembled(), "One bowl enabled group collection");
        test.setBlock(POT, Kitchen.POT.get());
        test.setBlock(BASKET, Kitchen.BASKET.get());
        var menu = open(CORNER);
        test.assertTrue(menu.assembled() && menu.tabs().size() == 3
                && menu.currentTab().pos().equals(test.absolutePos(BOWL)), "Counter did not open the nearest utensil");
        checkState(menu, POT, CookingMenu.IDLE);
        checkState(menu, BASKET, CookingMenu.IDLE);
    }

    private void start() {
        buildCounter();
        var pot = open(POT);
        pot.getSlot(0).set(new ItemStack(ReleaseChecks.item("soaked_soybeans"), 5));
        pot.getSlot(1).set(new ItemStack(Items.WATER_BUCKET));
        test.assertTrue(!pot.clickMenuButton(cook, CookingMenu.START) && pot.needsHeat(), "Cold counter heated a pot");
        test.setBlock(FIRE, Blocks.CAMPFIRE);
        test.assertTrue(pot.clickMenuButton(cook, CookingMenu.START), "Fire below the counter did not heat the pot");
        var basket = open(BASKET);
        basket.getSlot(0).set(RegionalMemes.SOYBEAN.toStack(5));
        test.assertTrue(!basket.clickMenuButton(cook, CookingMenu.START) && basket.missingCondition() == 3,
                "Soaking started without water");
        test.setBlock(BATH, Blocks.WATER_CAULDRON.defaultBlockState().setValue(LayeredCauldronBlock.LEVEL, 2));
        test.assertTrue(basket.clickMenuButton(cook, CookingMenu.START) && !basket.clickMenuButton(cook, CookingMenu.START)
                && test.getBlockState(BATH).getValue(LayeredCauldronBlock.LEVEL) == 1, "Wrong water cost for one batch");
        var bowl = open(CORNER);
        bowl.getSlot(0).set(new ItemStack(Items.HONEY_BOTTLE, 3));
        bowl.getSlot(1).set(new ItemStack(Items.GLOW_BERRIES, 3));
        test.assertTrue(bowl.clickMenuButton(cook, CookingMenu.START), "Cannot start a batch from the counter");
        var running = open(CORNER);
        checkState(running, POT, CookingMenu.RUNNING);
        checkState(running, BASKET, CookingMenu.RUNNING);
        test.runAfterDelay(10, () -> {
            test.setBlock(FIRE, Blocks.CAMPFIRE.defaultBlockState().setValue(BlockStateProperties.LIT, false));
            checkState(open(CORNER), POT, CookingMenu.PAUSED);
        });
        test.runAfterDelay(30, () -> {
            test.setBlock(FIRE, Blocks.CAMPFIRE);
            checkState(open(CORNER), POT, CookingMenu.RUNNING);
        });
        test.runAfterDelay(100, () -> {
            var menu = open(CORNER);
            checkState(menu, POT, CookingMenu.RUNNING);
            checkState(menu, BASKET, CookingMenu.READY);
            test.assertTrue(menu.readyCount() == 2 && test.getBlockState(BATH).getValue(LayeredCauldronBlock.LEVEL) == 1,
                    "Water charged twice or wrong number of completed batches");
        });
        test.runAfterDelay(165, () -> collect(pot, basket, bowl));
        test.runAfterDelay(275, () -> {
            var hopper = test.getBlockEntity(CORNER.below(), HopperBlockEntity.class);
            test.assertTrue(hopper.countItem(RegionalMemes.DIPPING_SAUCE.get()) == 1 && hopper.countItem(Items.GLASS_BOTTLE) == 1
                    && bowl.getSlot(0).getItem().getCount() == 1 && bowl.getSlot(1).getItem().getCount() == 1,
                    "Hopper under a counter took ingredients or missed a finished dish or bottle");
            test.succeed();
        });
    }

    private void collect(CookingMenu pot, CookingMenu basket, CookingMenu bowl) {
        var menu = open(CORNER);
        cook.containerMenu = menu;
        test.assertTrue(menu.readyCount() == 3 && menu.stillValid(cook), "Three ready utensils should be in reach");
        // The open bowl and pot remain connected, but this menu still lists the detached basket.
        test.setBlock(CORNER.south(), Blocks.AIR);
        test.assertTrue(!test.getBlockState(CORNER).getValue(BlockStateProperties.SOUTH)
                && menu.stillValid(cook) && open(CORNER).tabs().size() == 2
                && !menu.clickMenuButton(cook, CookingMenu.COLLECT) && basket.getSlot(2).getItem().getCount() == 4,
                "Stale counter reached disconnected output");
        test.setBlock(CORNER.south(), Kitchen.COUNTER.get());
        int first = CookingMenu.UTENSIL_SLOTS;
        for (int i = first; i < menu.slots.size(); i++) menu.getSlot(i).set(new ItemStack(Items.STONE, 64));
        test.assertTrue(!menu.clickMenuButton(cook, CookingMenu.COLLECT) && menu.readyCount() == 3,
                "Full inventory consumed ready output");
        var cooked = ReleaseChecks.item("cooked_soybeans");
        menu.getSlot(first).set(new ItemStack(cooked, 62));
        test.assertTrue(menu.clickMenuButton(cook, CookingMenu.COLLECT) && cook.getInventory().countItem(cooked) == 64
                && pot.getSlot(2).getItem().getCount() == 2 && menu.readyCount() == 3,
                "Partial stack did not take exactly two cooked beans");
        for (int i = first + 1; i < menu.slots.size(); i++) menu.getSlot(i).set(ItemStack.EMPTY);
        var sauce = bowl.getSlot(2).getItem().copy();
        test.assertTrue(sauce.has(DataComponents.POTION_CONTENTS) && menu.clickMenuButton(cook, CookingMenu.COLLECT)
                && menu.readyCount() == 0 && !menu.clickMenuButton(cook, CookingMenu.COLLECT), "Collection was not exhaustive");
        var inventory = cook.getInventory();
        test.assertTrue(inventory.countItem(cooked) == 66 && inventory.countItem(ReleaseChecks.item("soaked_soybeans")) == 4
                && inventory.countItem(Items.BUCKET) == 1 && inventory.countItem(Items.GLASS_BOTTLE) == 1
                && menu.slots.stream().skip(first).anyMatch(slot -> ItemStack.matches(sauce, slot.getItem())),
                "Missing output, container or sauce components");
        test.assertTrue(pot.getSlot(0).getItem().getCount() == 1 && basket.getSlot(0).getItem().getCount() == 1
                && bowl.getSlot(0).getItem().getCount() == 2 && bowl.getSlot(1).getItem().getCount() == 2,
                "Collection moved ingredients");
        checkState(menu, POT, CookingMenu.IDLE);
        cook.containerMenu = cook.inventoryMenu;
        test.setBlock(CORNER.below(), Blocks.HOPPER);
        test.assertTrue(bowl.clickMenuButton(cook, CookingMenu.START), "Cannot restart bowl for local hopper");
    }
}
