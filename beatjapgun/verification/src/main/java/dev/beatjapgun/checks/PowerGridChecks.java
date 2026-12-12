package dev.beatjapgun.checks;

import dev.beatjapgun.power.BatteryBoxBlock;
import dev.beatjapgun.power.BatteryBoxBlockEntity;
import dev.beatjapgun.power.BatteryBoxMenu;
import dev.beatjapgun.power.IndustryMetrics;
import dev.beatjapgun.power.PowerCableBlock;
import dev.beatjapgun.power.PowerGrid;
import dev.beatjapgun.power.PoweredMachineBlock;
import dev.beatjapgun.power.WirePostBlock;
import net.minecraft.commands.arguments.EntityAnchorArgument;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.resources.Identifier;
import net.minecraft.util.ProblemReporter;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.EntityTypes;
import net.minecraft.world.inventory.ContainerInput;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.item.context.UseOnContext;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.storage.TagValueInput;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.capabilities.BlockCapability;
import net.neoforged.neoforge.capabilities.Capabilities;
import net.neoforged.neoforge.transfer.transaction.Transaction;

final class PowerGridChecks {
    private static final BlockPos FIRST = new BlockPos(1, 1, 2);
    private static final int CAPACITY = BatteryBoxBlockEntity.CAPACITY;

    static void cableTransfer(GameTestHelper test) {
        var last = FIRST.east(3);
        var source = placeBattery(test, FIRST, CAPACITY);
        var target = placeBattery(test, last, 0);
        for (int i = 1; i < 3; i++) {
            var pos = FIRST.east(i);
            test.setBlock(pos.below(), Blocks.STONE);
            test.setBlock(pos, PowerCableBlock.BLOCK.get());
        }
        var level = test.getLevel();
        var sourcePos = test.absolutePos(FIRST);
        var targetPos = test.absolutePos(last);
        test.setBlock(FIRST.north(), Blocks.REDSTONE_BLOCK);
        test.setBlock(last.north(), Blocks.REDSTONE_BLOCK);
        test.runAfterDelay(2, () -> {
            test.assertTrue(energy(target) == 0, "A powered battery does not discharge");
            test.setBlock(FIRST.north(), Blocks.AIR);
            var cable = level.getBlockState(test.absolutePos(FIRST.east()));
            test.assertTrue(cable.getValue(PowerCableBlock.WEST) && cable.getValue(PowerCableBlock.EAST),
                    "Cable arms connect to the battery and the next cable");
        });
        test.runAfterDelay(3, () -> test.assertTrue(energy(target) == PowerGrid.TRANSFER_LIMIT,
                "A cable transfers 512 FE in one tick"));
        test.runAfterDelay(6, () -> {
            test.assertTrue(energy(target) == 4 * PowerGrid.TRANSFER_LIMIT && energy(source) + energy(target) == CAPACITY,
                    "The cable transfers without loss into a redstone-powered battery");
            var before = IndustryMetrics.snapshot(level);
            test.assertTrue(PoweredMachineBlock.setDamaged(level, sourcePos, true), "The charged battery can be damaged");
            var after = IndustryMetrics.snapshot(level);
            test.assertTrue(after.storedFe() == before.storedFe() && before.connectedMachines() == after.connectedMachines() + 2,
                    "Damage leaves all stored FE in the snapshot but isolates both endpoints");
            test.assertTrue(level.getBlockEntity(sourcePos) == source, "Damage preserves the block entity");
            var handler = level.getCapability(Capabilities.Energy.BLOCK, sourcePos, Direction.EAST);
            test.assertTrue(handler.getAmountAsInt() == CAPACITY - 4 * PowerGrid.TRANSFER_LIMIT,
                    "The damaged battery retains its charge in the FE capability");
            try (var transaction = Transaction.openRoot()) {
                test.assertTrue(handler.insert(1, transaction) == 0 && handler.extract(1, transaction) == 0,
                        "A damaged machine rejects FE input and output");
            }
        });
        test.runAfterDelay(8, () -> {
            test.assertTrue(energy(target) == 4 * PowerGrid.TRANSFER_LIMIT, "Damage suspends grid output");
            var player = test.makeMockPlayer(GameType.SURVIVAL);
            player.setNoGravity(true);
            player.snapTo(Vec3.atBottomCenterOf(sourcePos.south(2)));
            player.lookAt(EntityAnchorArgument.Anchor.EYES, Vec3.atCenterOf(sourcePos));
            var wrench = new ItemStack(BuiltInRegistries.ITEM.getValue(Identifier.fromNamespaceAndPath("beatjapgun", "wrench")));
            player.setItemInHand(InteractionHand.MAIN_HAND, wrench);
            var use = new UseOnContext(player, InteractionHand.MAIN_HAND, (BlockHitResult) player.pick(4, 1, false));
            wrench.onItemUseFirst(use);
            for (int i = 0; i < 39; i++) player.tick();
            player.releaseUsingItem();
            test.assertTrue(source.isDamaged(), "Releasing the wrench one tick early cancels repair");
            wrench.onItemUseFirst(use);
            for (int i = 0; i < 40; i++) player.tick();
            test.assertTrue(!source.isDamaged() && level.getBlockEntity(sourcePos) == source, "Forty ticks repair in place");
        });
        test.runAfterDelay(9, () -> {
            test.assertTrue(energy(target) == 5 * PowerGrid.TRANSFER_LIMIT, "After repair the grid resumes");
            test.assertTrue(level.getCapability(Capabilities.Energy.BLOCK, targetPos, Direction.WEST) == target.energyStorage(),
                    "The grid and external FE users share the same storage and tick limits");
            test.succeed();
        });
    }

    static void aerialWire(GameTestHelper test) {
        var near = FIRST.east(16);
        var far = FIRST.east(17);
        for (var pos : new BlockPos[]{FIRST, near, far}) {
            test.setBlock(pos.below(), Blocks.STONE);
            test.setBlock(pos, WirePostBlock.BLOCK.get());
        }
        var coil = BuiltInRegistries.ITEM.getValue(Identifier.fromNamespaceAndPath("beatjapgun", "copper_wire_coil"));
        var player = test.makeMockPlayer(GameType.SURVIVAL);
        var stack = new ItemStack(coil, 2);
        player.setItemInHand(InteractionHand.MAIN_HAND, stack);
        var level = test.getLevel();
        var firstPos = test.absolutePos(FIRST);
        var nearPos = test.absolutePos(near);
        test.useBlock(FIRST, player);
        test.useBlock(far, player);
        test.assertTrue(PowerGrid.wireLinks(level, firstPos).isEmpty() && stack.getCount() == 2,
                "A 17-block span is rejected without consuming the coil");
        test.useBlock(FIRST, player);
        test.useBlock(near, player);
        test.assertTrue(PowerGrid.wireLinks(level, firstPos).equals(java.util.List.of(nearPos)) && stack.getCount() == 1,
                "A 16-block span consumes one coil and records the link");
        var source = placeBattery(test, FIRST.south(), CAPACITY);
        var target = placeBattery(test, near.south(), 0);
        test.runAfterDelay(1, () -> {
            test.assertTrue(energy(target) == PowerGrid.TRANSFER_LIMIT, "The aerial wire conducts without loss");
            test.setBlock(FIRST.north(), Blocks.REDSTONE_BLOCK);
            test.assertTrue(PowerGrid.wireLinks(level, firstPos).isEmpty() && PowerGrid.wireLinks(level, nearPos).isEmpty(),
                    "Redstone severs the link at both poles");
            test.assertItemEntityCountIs(coil, FIRST, 1, 1);
        });
        test.runAfterDelay(3, () -> {
            test.assertTrue(energy(target) == PowerGrid.TRANSFER_LIMIT && energy(source) == CAPACITY - PowerGrid.TRANSFER_LIMIT,
                    "The severed wire no longer conducts");
            test.setBlock(FIRST.north(), Blocks.AIR);
            test.useBlock(FIRST, player);
            test.useBlock(near, player);
            var post = level.getBlockState(nearPos);
            var cut = level.getCapability(BlockCapability.createVoid(
                    Identifier.fromNamespaceAndPath("beatjap", "sabotage"), Runnable.class), nearPos, null);
            cut.run();
            cut.run();
            test.assertTrue(stack.isEmpty() && level.getBlockState(nearPos) == post
                    && PowerGrid.wireLinks(level, firstPos).isEmpty() && PowerGrid.wireLinks(level, nearPos).isEmpty(),
                    "Sabotage preserves the post and removes the paid link at both ends");
            test.assertItemEntityCountIs(coil, near, 1, 1);
            test.succeed();
        });
    }

    static void batteryStorage(GameTestHelper test) {
        var level = test.getLevel();
        var pos = test.absolutePos(FIRST);
        var battery = placeBattery(test, FIRST, CAPACITY);
        test.assertTrue(comparator(test, FIRST) == 15, "A full battery gives comparator strength 15");
        var player = test.makeMockPlayer(GameType.SURVIVAL);
        var menu = (BatteryBoxMenu) level.getBlockState(pos).getMenuProvider(level, pos)
                .createMenu(1, player.getInventory(), player);
        player.getInventory().setItem(9, new ItemStack(Items.COAL));
        menu.clicked(0, 0, ContainerInput.PICKUP, player);
        test.assertTrue(menu.getCarried().isEmpty() && menu.getSlot(0).getItem().is(Items.COAL),
                "Battery inventory is read-only");
        try (var transaction = Transaction.openRoot()) {
            test.assertTrue(battery.energyStorage().extract(1, transaction) == 1, "A working battery releases charge");
            transaction.commit();
        }
        test.assertTrue(comparator(test, FIRST) == 14, "The comparator falls as the stored energy falls");

        test.assertTrue(new ItemStack(Items.IRON_PICKAXE).isCorrectToolForDrops(level.getBlockState(pos)),
                "A pickaxe can harvest a charged battery");
        test.assertTrue(level.destroyBlock(pos, true), "Battery mining creates a drop");
        var drops = test.getEntities(EntityTypes.ITEM, FIRST, 1);
        test.assertTrue(drops.size() == 1, "Mining drops one battery");
        var item = drops.getFirst().getItem().copy();
        test.assertTrue(item.is(BatteryBoxBlock.ITEM.get()) && item.getOrDefault(BatteryBoxBlock.STORED_ENERGY.get(), 0) == CAPACITY - 1,
                "The drop stores the exact charge in its item component");

        var next = FIRST.east();
        test.setBlock(next.below(), Blocks.STONE);
        var support = test.absolutePos(next.below());
        var hit = new BlockHitResult(Vec3.atCenterOf(support).add(0, .5, 0), Direction.UP, support, false);
        var context = new BlockPlaceContext(level, player, InteractionHand.MAIN_HAND, item, hit);
        test.assertTrue(BatteryBoxBlock.ITEM.get().place(context).consumesAction(), "The dropped battery can be placed");
        test.assertTrue(energy(test.getBlockEntity(next, BatteryBoxBlockEntity.class)) == CAPACITY - 1
                && comparator(test, next) == 14, "Placement restores the charge and comparator output");
        test.succeed();
    }

    private static BatteryBoxBlockEntity placeBattery(GameTestHelper test, BlockPos pos, int charge) {
        test.setBlock(pos, BatteryBoxBlock.BLOCK.get());
        var battery = test.getBlockEntity(pos, BatteryBoxBlockEntity.class);
        if (charge != 0) {
            var tag = new CompoundTag();
            tag.putInt("energy", charge);
            battery.loadWithComponents(TagValueInput.create(ProblemReporter.DISCARDING, test.getLevel().registryAccess(), tag));
        }
        return battery;
    }

    private static int energy(BatteryBoxBlockEntity battery) { return battery.energyStorage().getAmountAsInt(); }

    private static int comparator(GameTestHelper test, BlockPos relative) {
        var level = test.getLevel();
        var pos = test.absolutePos(relative);
        return level.getBlockState(pos).getAnalogOutputSignal(level, pos, Direction.NORTH);
    }
}
