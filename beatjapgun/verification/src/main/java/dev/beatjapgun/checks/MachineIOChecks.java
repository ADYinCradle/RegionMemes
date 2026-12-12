package dev.beatjapgun.checks;

import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.industry.AmmoPressBlock;
import dev.beatjapgun.industry.AmmoPressBlockEntity;
import dev.beatjapgun.power.PoweredMachineBlock;
import dev.beatjapgun.power.io.FaceMode;
import net.minecraft.commands.arguments.EntityAnchorArgument.Anchor;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.util.ProblemReporter;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.context.UseOnContext;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.HopperBlock;
import net.minecraft.world.level.block.entity.HopperBlockEntity;
import net.minecraft.world.level.storage.TagValueInput;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.capabilities.Capabilities;
import net.neoforged.neoforge.transfer.item.ItemResource;
import net.neoforged.neoforge.transfer.transaction.Transaction;

final class MachineIOChecks {
    static void faces(GameTestHelper test) {
        var site = new BlockPos(3, 2, 2);
        var level = test.getLevel();
        test.setBlock(site, AmmoPressBlock.BLOCK.get());
        var press = test.getBlockEntity(site, AmmoPressBlockEntity.class);
        var pos = press.getBlockPos();
        var faces = press.itemFaces();
        var west = test.getAbsoluteDirection(Direction.WEST);
        var handler = level.getCapability(Capabilities.Item.BLOCK, pos, west);
        var player = test.makeMockPlayer(GameType.SURVIVAL);
        player.setNoGravity(true);
        player.snapTo(Vec3.atBottomCenterOf(pos.relative(west, 2)));
        player.lookAt(Anchor.EYES, Vec3.atCenterOf(pos));
        var wrench = new ItemStack(BuiltInRegistries.ITEM.getValue(Armory.id("wrench")));
        player.setItemInHand(InteractionHand.MAIN_HAND, wrench);
        var use = new UseOnContext(player, InteractionHand.MAIN_HAND, (BlockHitResult) player.pick(4, 1, false));
        player.setShiftKeyDown(true);
        wrench.onItemUseFirst(use);
        wrench.onItemUseFirst(use);
        test.assertTrue(faces.mode(west) == FaceMode.OUTPUT, "Reverse skips fuel on the press");
        player.setShiftKeyDown(false);
        wrench.onItemUseFirst(use);
        test.assertTrue(handler.size() == 0, "Forward closes the cached side handler");
        PoweredMachineBlock.setDamaged(level, pos, true);
        wrench.onItemUseFirst(use);
        for (int i = 0; i < 40; i++) player.tick();
        test.assertTrue(!press.isDamaged() && faces.mode(west) == FaceMode.OFF, "Repair takes priority over cycling");

        faces.set(Direction.DOWN, FaceMode.INPUT);
        var saved = press.saveWithoutMetadata(level.registryAccess());
        press.loadWithComponents(TagValueInput.create(ProblemReporter.DISCARDING, level.registryAccess(), new CompoundTag()));
        for (var side : Direction.values()) {
            test.assertTrue(faces.mode(side) == FaceMode.BOTH && level.getCapability(Capabilities.Item.BLOCK, pos, side) != null,
                    "Old presses expose all six sides");
        }
        press.loadWithComponents(TagValueInput.create(ProblemReporter.DISCARDING, level.registryAccess(), saved));
        test.assertTrue(handler.size() == 0 && faces.mode(Direction.DOWN) == FaceMode.INPUT, "Face settings survive reload");
        test.setBlock(site.west(), Blocks.HOPPER.defaultBlockState().setValue(HopperBlock.FACING, Direction.EAST));
        test.setBlock(site.below(), Blocks.HOPPER);
        var feed = test.getBlockEntity(site.west(), HopperBlockEntity.class);
        var drain = test.getBlockEntity(site.below(), HopperBlockEntity.class);
        feed.setItem(0, new ItemStack(Items.IRON_NUGGET));
        press.setItem(AmmoPressBlockEntity.OUTPUT, Armory.RIFLE_AMMO.toStack(2));
        var input = ItemResource.of(Items.IRON_NUGGET);
        var output = ItemResource.of(Armory.RIFLE_AMMO.get());
        test.runAfterDelay(10, () -> {
            test.assertTrue(!feed.isEmpty() && drain.isEmpty(), "Closed feed and input-only bottom block both hoppers");
            faces.set(west, FaceMode.BOTH);
            faces.set(Direction.DOWN, FaceMode.OUTPUT);
            try (var tx = Transaction.openRoot()) {
                test.assertTrue(handler.extract(output, 2, tx) == 2, "An uncommitted extraction can be simulated");
            }
            try (var tx = Transaction.openRoot()) {
                test.assertTrue(handler.insert(input, 1, tx) == 1 && handler.extract(input, 1, tx) == 0
                        && handler.extract(output, 1, tx) == 1 && level.getCapability(Capabilities.Item.BLOCK, pos, null) == null,
                        "Only products can leave the machine");
                tx.commit();
            }
        });
        test.runAfterDelay(22, () -> {
            test.assertTrue(feed.isEmpty() && press.countItem(Items.IRON_NUGGET) == 2 && press.getItem(AmmoPressBlockEntity.OUTPUT).isEmpty()
                    && drain.countItem(Armory.RIFLE_AMMO.get()) == 1, "Both routes conserve inputs and outputs after rollback");
            test.succeed();
        });
    }
}
