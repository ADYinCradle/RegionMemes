package dev.beatjapgun.checks;

import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.emplaced.EmplacementBlockEntity;
import dev.beatjapgun.emplaced.EmplacementItem;
import dev.beatjapgun.emplaced.Emplacements;
import dev.beatjapgun.industry.MaterialTier;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.network.chat.Component;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.EntityTypes;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.Vec3;

final class EmplacementChecks {
    private static final BlockPos POS = new BlockPos(3, 1, 2);

    private static ItemStack kit(String id, int rounds) {
        var stack = new ItemStack(BuiltInRegistries.ITEM.getValue(Armory.id(id)));
        stack.set(DataComponents.CUSTOM_NAME, Component.literal("Field kit"));
        stack.set(Armory.MATERIAL_TIER.get(), MaterialTier.DIAMOND);
        stack.set(Emplacements.ROUNDS.get(), rounds);
        return stack;
    }

    private static boolean place(GameTestHelper test, Player player, ItemStack stack) {
        var support = test.absolutePos(POS.below());
        var hit = new BlockHitResult(Vec3.atBottomCenterOf(support.above()), Direction.UP, support, false);
        player.setItemInHand(InteractionHand.MAIN_HAND, stack);
        var context = new BlockPlaceContext(player, InteractionHand.MAIN_HAND, stack, hit);
        return ((EmplacementItem) stack.getItem()).place(context).consumesAction();
    }

    @SuppressWarnings("removal")
    static void occupancy(GameTestHelper test) {
        var level = test.getLevel();
        var pos = test.absolutePos(POS);
        var player = test.makeMockPlayer(GameType.SURVIVAL);
        player.snapTo(Vec3.atBottomCenterOf(pos.east(2)));
        var original = kit("maxim_type24", 93);
        test.setBlock(POS.below(), Blocks.STONE);
        test.assertTrue(place(test, player, original.copy()) && player.getMainHandItem().isEmpty(), "Deploy consumes one kit");
        var station = test.getBlockEntity(POS, EmplacementBlockEntity.class);
        test.useBlock(POS, player);
        test.assertFalse(station.occupied(), "No entry during setup");
        test.runAfterDelay(30, () -> {
            var friend = test.makeMockServerPlayerInLevel();
            try {
                friend.snapTo(Vec3.atBottomCenterOf(pos.west(2)));
                test.useBlock(POS, player);
                test.useBlock(POS, friend);
                test.assertTrue(station.operator() == player && !friend.isPassenger()
                        && test.getEntities(Emplacements.SEAT.get(), POS, 1).size() == 1, "One seat for two contenders");
                friend.gameMode.destroyBlock(pos);
                test.assertTrue(level.getBlockEntity(pos) == station, "An occupied station cannot be mined");
                player.setShiftKeyDown(true);
                player.rideTick();
                player.setShiftKeyDown(false);
                test.useBlock(POS, friend);
                test.assertTrue(station.operator() == friend, "Sneak releases the seat for the other player");
            } finally {
                level.getServer().getPlayerList().remove(friend);
            }
            test.useBlock(POS, player);
            test.assertTrue(station.operator() == player, "Logout permits immediate re-entry");
            var saved = station.saveWithFullMetadata(level.registryAccess());
            level.removeBlockEntity(pos);
            level.setBlockEntity(BlockEntity.loadStatic(pos, level.getBlockState(pos), saved, level.registryAccess()));
            var restored = test.getBlockEntity(POS, EmplacementBlockEntity.class);
            test.assertTrue(!player.isPassenger() && !restored.occupied() && restored.rounds() == 93,
                    "Unloading releases the occupant. Only the equipment survives a reload");
            test.useBlock(POS, player);
            player.setHealth(0);
        });
        test.runAfterDelay(32, () -> {
            var next = test.makeMockPlayer(GameType.SURVIVAL);
            next.snapTo(Vec3.atBottomCenterOf(pos.east(2)));
            test.useBlock(POS, next);
            test.assertTrue(next.isPassenger(), "Death releases the seat");
            test.setBlock(POS.below(), Blocks.AIR);
            var drops = test.getEntities(EntityTypes.ITEM, POS, 1);
            test.assertTrue(!next.isPassenger() && test.getEntities(Emplacements.SEAT.get(), POS, 1).isEmpty()
                    && drops.size() == 1 && ItemStack.matches(original, drops.getFirst().getItem()),
                    "Losing support removes the seat and drops exactly the original kit");
            test.succeed();
        });
    }

    static void packing(GameTestHelper test) {
        var player = test.makeMockPlayer(GameType.SURVIVAL);
        player.snapTo(Vec3.atBottomCenterOf(test.absolutePos(POS.east(2))));
        var original = kit("mortar_82", 1);
        var held = original.copy();
        test.setBlock(POS.below(), Blocks.OAK_SLAB);
        test.assertTrue(!place(test, player, held) && ItemStack.matches(held, original), "No sturdy top, no placement");
        test.setBlock(POS.below(), Blocks.STONE);
        test.assertTrue(place(test, player, held), "Solid ground accepts the same item");
        player.setShiftKeyDown(true);
        for (int tick = 30; tick < 50; tick += 4) test.runAfterDelay(tick, () -> test.useBlock(POS, player));
        test.runAfterDelay(50, () -> {
            test.assertTrue(player.getMainHandItem().isEmpty(), "Packing takes a full second");
            test.useBlock(POS, player);
            test.assertTrue(test.getLevel().isEmptyBlock(test.absolutePos(POS))
                    && player.getInventory().countItem(original.getItem()) == 1
                    && ItemStack.matches(original, player.getMainHandItem()) && test.getEntities(EntityTypes.ITEM, POS, 1).isEmpty(),
                    "Packing returns one intact kit without a second drop");
            test.succeed();
        });
    }
}
