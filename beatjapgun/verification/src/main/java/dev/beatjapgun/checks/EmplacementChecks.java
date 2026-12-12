package dev.beatjapgun.checks;

import dev.beatjapgun.armor.ArmorPlates;
import dev.beatjapgun.armor.PlateTier;
import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.emplaced.EmplacementAim;
import dev.beatjapgun.emplaced.EmplacementBlockEntity;
import dev.beatjapgun.emplaced.EmplacementConfig;
import dev.beatjapgun.emplaced.EmplacementItem;
import dev.beatjapgun.emplaced.EmplacementSeat;
import dev.beatjapgun.emplaced.Emplacements;
import dev.beatjapgun.industry.MaterialTier;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.commands.arguments.EntityAnchorArgument.Anchor;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.network.chat.Component;
import net.minecraft.tags.DamageTypeTags;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.EntityTypes;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.AnvilMenu;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.item.enchantment.EnchantmentHelper;
import net.minecraft.world.item.enchantment.EnchantmentInstance;
import net.minecraft.world.item.enchantment.Enchantments;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.EntityHitResult;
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
                player.getInventory().setItem(3, Armory.RIFLE_AMMO.toStack(2));
                EmplacementSeat.control(player, new Emplacements.Control(player.getVehicle().getId(), true));
                player.setShiftKeyDown(true);
                player.rideTick();
                player.setShiftKeyDown(false);
                test.useBlock(POS, friend);
                test.assertTrue(station.operator() == friend && !station.reloading()
                        && player.getInventory().countItem(Armory.RIFLE_AMMO.get()) == 2,
                        "Sneak releases the seat and cancels the pending transfer without charging");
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

    private static EmplacementBlockEntity setup(GameTestHelper test, BlockPos at, String name, int count) {
        test.setBlock(at.below(), Blocks.STONE);
        test.setBlock(at, BuiltInRegistries.BLOCK.getValue(Armory.id(name)), Direction.EAST);
        var station = test.getBlockEntity(at, EmplacementBlockEntity.class);
        station.deploy(kit(name, count));
        return station;
    }

    private static Player mount(GameTestHelper test, BlockPos at) {
        var player = test.makeMockPlayer(GameType.SURVIVAL);
        player.snapTo(Vec3.atBottomCenterOf(test.absolutePos(at.west(2))));
        test.useBlock(at, player);
        player.rideTick();
        return player;
    }

    private static LivingEntity target(GameTestHelper test, Vec3 pos) {
        var target = test.spawnWithNoFreeWill(EntityTypes.COW, test.relativeVec(pos));
        target.setNoGravity(true);
        target.getAttribute(Attributes.MAX_HEALTH).setBaseValue(200);
        target.setHealth(200);
        return target;
    }

    static void fire(GameTestHelper test) {
        var station = setup(test, POS, "type92_hmg", 29);
        var helper = test.makeMockPlayer(GameType.SURVIVAL);
        helper.snapTo(Vec3.atBottomCenterOf(test.absolutePos(POS.north(2))));
        helper.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Armory.RIFLE_AMMO.get(), 5));
        test.runAfterDelay(31, () -> {
            var player = mount(test, POS);
            var fire = new Emplacements.Control(player.getVehicle().getId(), false);
            EmplacementSeat.control(helper, fire);
            test.assertTrue(station.rounds() == 29, "The seat id alone grants no control");
            var cow = target(test, Vec3.atBottomCenterOf(test.absolutePos(POS.east(8))));
            player.lookAt(Anchor.EYES, cow.getBoundingBox().getCenter());
            test.useBlock(POS, helper);
            EmplacementSeat.control(player, fire);
            EmplacementSeat.control(player, fire);
            test.assertTrue(station.reloading() && station.rounds() == 28 && cow.getHealth() == 182,
                    "One tiered hit while a teammate supplies, duplicate input rejected");
            cow.discard();
        });
        test.runAfterDelay(93, () -> {
            test.assertTrue(station.rounds() == 30 && helper.getMainHandItem().getCount() == 3,
                    "Only the two free slots are paid for");
            station.operator().stopRiding();
            test.setBlock(POS.below(), Blocks.AIR);
            var drops = test.getEntities(EntityTypes.ITEM, POS, 1);
            test.assertTrue(drops.size() == 1 && ItemStack.matches(drops.getFirst().getItem(), kit("type92_hmg", 30)),
                    "The drop includes the new balance exactly once");
            test.succeed();
        });
    }

    private static ItemStack protectedChest(GameTestHelper test, Player player) {
        var registry = test.getLevel().registryAccess().lookupOrThrow(Registries.ENCHANTMENT);
        var options = new ArrayList<EnchantmentInstance>();
        for (var key : List.of(Enchantments.PROTECTION, Enchantments.FIRE_PROTECTION, Enchantments.PROJECTILE_PROTECTION,
                Enchantments.BLAST_PROTECTION)) options.add(new EnchantmentInstance(registry.getOrThrow(key), 4));
        var chest = new ItemStack(Items.NETHERITE_CHESTPLATE);
        while (options.size() > 1) {
            var next = options.removeFirst();
            int before = options.size();
            EnchantmentHelper.filterCompatibleEnchantments(options, next);
            test.assertTrue(options.size() == before, "The enchanting table must retain all other protections");
            chest.enchant(next.enchantment(), next.level());
        }
        var menu = new AnvilMenu(1, player.getInventory());
        menu.getSlot(AnvilMenu.INPUT_SLOT).set(chest);
        menu.getSlot(AnvilMenu.ADDITIONAL_SLOT).set(EnchantmentHelper.createBook(options.getFirst()));
        var result = menu.getSlot(AnvilMenu.RESULT_SLOT).getItem().copy();
        test.assertTrue(result.getEnchantments().size() == 4, "The anvil accepts the fourth protection");
        result.remove(DataComponents.ATTRIBUTE_MODIFIERS);
        var plate = new ArmorPlates.Plate(PlateTier.NETHERITE, 40);
        result.set(ArmorPlates.PLATES.get(), List.of(plate, plate));
        return result;
    }

    static void blast(GameTestHelper test) {
        var at = POS.above(16);
        var ground = at.east(14).below();
        var station = setup(test, at, "mortar_82", 1);
        test.setBlock(ground, Blocks.GLASS);
        test.setBlock(ground.north(), Blocks.CHEST);
        test.runAfterDelay(31, () -> {
            var player = mount(test, at);
            int id = player.getVehicle().getId();
            var fire = new Emplacements.Control(id, false);
            player.setXRot(-80);
            EmplacementSeat.control(player, fire);
            test.assertTrue(station.rounds() == 1, "No landing cell, no consumption");
            player.lookAt(Anchor.EYES, Vec3.atBottomCenterOf(test.absolutePos(ground.above())));
            var aim = EmplacementAim.trace(player, station);
            test.assertTrue(aim.valid(), "Expected a loaded arc, got " + aim.error());
            var point = aim.arc().get(aim.arc().size() * 2 / 3);
            var direct = target(test, point.add(0, -.6, 0));
            var chest = protectedChest(test, player);
            direct.setItemSlot(EquipmentSlot.CHEST, chest);
            var helmet = new ItemStack(Items.LEATHER_HELMET);
            helmet.remove(DataComponents.ATTRIBUTE_MODIFIERS);
            helmet.enchant(test.getLevel().registryAccess().lookupOrThrow(Registries.ENCHANTMENT).getOrThrow(Enchantments.BLAST_PROTECTION), 4);
            direct.setItemSlot(EquipmentSlot.HEAD, helmet);
            var hit = EmplacementAim.trace(player, station).hit();
            test.assertTrue(hit instanceof EntityHitResult entity && entity.getEntity() == direct, "The arc stops at the first collision");
            var center = hit.getLocation();
            var half = target(test, center.add(4 + direct.getBbWidth() / 2, -.4, 0));
            var glass = BlockPos.containing(center).north();
            var level = test.getLevel();
            level.setBlockAndUpdate(glass, Blocks.GLASS.defaultBlockState());
            test.assertTrue(EmplacementConfig.TERRAIN.get(), "Terrain damage defaults to enabled");
            EmplacementConfig.TERRAIN.set(false);
            try {
                EmplacementSeat.control(player, fire);
            } finally {
                EmplacementConfig.TERRAIN.set(true);
            }
            var source = direct.getLastDamageSource();
            test.assertTrue(source != null && source.is(DamageTypeTags.IS_EXPLOSION) && !source.is(DamageTypeTags.IS_PROJECTILE)
                    && Math.abs(direct.getHealth() - 186.56) < .001 && Math.abs(ArmorPlates.of(chest).getFirst().remaining() - 35.2) < .001,
                    "One blast, 40% to plates, protection capped at 80%, health " + direct.getHealth());
            test.assertTrue(Math.abs(half.getHealth() - 144) < .001 && level.getBlockState(glass).is(Blocks.GLASS),
                    "Half damage at four blocks from the box, terrain stays intact");
            half.discard();
            direct.discard();
            level.removeBlock(glass, false);
            player.getInventory().setItem(2, new ItemStack(station.kind.ammo(), 2));
            EmplacementSeat.control(player, new Emplacements.Control(id, true));
        });
        test.runAfterDelay(114, () -> {
            var player = station.operator();
            test.assertTrue(station.rounds() == 1 && player.getInventory().countItem(station.kind.ammo()) == 1,
                    "Reload takes one round from inventory");
            EmplacementSeat.control(player, new Emplacements.Control(player.getVehicle().getId(), false));
            test.assertTrue(test.getLevel().isEmptyBlock(test.absolutePos(ground))
                    && test.getLevel().getBlockState(test.absolutePos(ground.north())).is(Blocks.CHEST),
                    "Terrain enabled breaks the struck glass but not the adjacent chest");
            test.setBlock(ground.north(), Blocks.AIR);
            player.stopRiding();
            test.setBlock(at, Blocks.AIR);
            test.setBlock(at.below(), Blocks.AIR);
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
