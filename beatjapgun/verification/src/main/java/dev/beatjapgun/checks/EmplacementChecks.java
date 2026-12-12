package dev.beatjapgun.checks;

import com.google.gson.JsonParser;
import com.mojang.serialization.JsonOps;
import dev.beatjapgun.armor.ArmorPlates;
import dev.beatjapgun.armor.PlateTier;
import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.emplaced.EmplacementAim;
import dev.beatjapgun.emplaced.EmplacementBlockEntity;
import dev.beatjapgun.emplaced.EmplacementConfig;
import dev.beatjapgun.emplaced.EmplacementImpactEvent;
import dev.beatjapgun.emplaced.EmplacementItem;
import dev.beatjapgun.emplaced.EmplacementSeat;
import dev.beatjapgun.emplaced.Emplacements;
import dev.beatjapgun.industry.MaterialTier;
import java.util.ArrayList;
import java.util.List;
import java.util.function.Consumer;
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
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.EntityHitResult;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.common.NeoForge;

final class EmplacementChecks {
    private static final BlockPos POS = new BlockPos(3, 1, 2);

    static ItemStack kit(String id, int rounds) {
        var stack = new ItemStack(BuiltInRegistries.ITEM.getValue(Armory.id(id)));
        stack.set(DataComponents.CUSTOM_NAME, Component.literal("Field kit"));
        stack.set(Armory.MATERIAL_TIER.get(), MaterialTier.DIAMOND);
        stack.set(Emplacements.ROUNDS.get(), rounds);
        return stack;
    }

    private static BlockPlaceContext placement(GameTestHelper test, BlockPos at, Player player, ItemStack stack) {
        var support = test.absolutePos(at.below());
        var hit = new BlockHitResult(Vec3.atBottomCenterOf(support.above()), Direction.UP, support, false);
        player.setItemInHand(InteractionHand.MAIN_HAND, stack);
        return new BlockPlaceContext(player, InteractionHand.MAIN_HAND, stack, hit);
    }

    static boolean place(GameTestHelper test, BlockPos at, Player player, ItemStack stack) {
        var context = placement(test, at, player, stack);
        var item = (EmplacementItem) stack.getItem();
        var preview = item.canDeploy(context, item.getBlock().getStateForPlacement(context));
        var placed = item.place(context).consumesAction();
        test.assertTrue(preview == placed, "Preview and placement disagree at " + at);
        return placed;
    }

    @SuppressWarnings("removal")
    static void occupancy(GameTestHelper test) {
        var level = test.getLevel();
        var pos = test.absolutePos(POS);
        var player = test.makeMockPlayer(GameType.SURVIVAL);
        player.snapTo(Vec3.atBottomCenterOf(pos.east(2)));
        var original = kit("maxim_type24", 93);
        test.setBlock(POS.below(), Blocks.STONE);
        test.assertTrue(place(test, POS, player, original.copy()) && player.getMainHandItem().isEmpty(), "Deploy consumes one kit");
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

    static EmplacementBlockEntity setup(GameTestHelper test, BlockPos at, String name, int count) {
        test.setBlock(at.below(), Blocks.STONE);
        test.setBlock(at, BuiltInRegistries.BLOCK.getValue(Armory.id(name)), Direction.EAST);
        var station = test.getBlockEntity(at, EmplacementBlockEntity.class);
        station.deploy(kit(name, count));
        return station;
    }

    static Player mount(GameTestHelper test, BlockPos at) {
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
        test.assertTrue(!place(test, POS, player, held) && ItemStack.matches(held, original), "No sturdy top, no placement");
        test.setBlock(POS.below(), Blocks.STONE);
        test.assertTrue(place(test, POS, player, held), "Solid ground accepts the same item");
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

    private static void platform(GameTestHelper test, BlockPos at) {
        for (var pos : BlockPos.betweenClosed(at.offset(-1, -1, -1), at.offset(1, -1, 1)))
            test.setBlock(pos, Blocks.STONE);
    }

    static void footprint(GameTestHelper test) {
        var level = test.getLevel();
        var player = test.makeMockPlayer(GameType.SURVIVAL);
        var corner = POS.east().south();
        player.snapTo(Vec3.atBottomCenterOf(test.absolutePos(POS.east(2))));
        var drum = kit("barrel_projector", 1);
        for (var pos : List.of(POS, POS.east(), POS.south())) test.setBlock(pos.below(), Blocks.STONE);
        test.assertFalse(place(test, POS, player, drum.copy()), "The southeast support is missing");
        test.setBlock(corner.below(), Blocks.STONE);
        test.assertTrue(place(test, POS, player, drum.copy()), "The northwest tile anchors a 2x2 footprint");
        var large = POS.east(8);
        platform(test, large);
        var edge = large.north().west();
        test.setBlock(edge, Blocks.OAK_SLAB);
        var owner = test.makeMockPlayer(GameType.SURVIVAL);
        owner.snapTo(Vec3.atBottomCenterOf(test.absolutePos(large.west(2))));
        var original = kit("type92_infantry_gun", 1);
        original.set(DataComponents.ITEM_MODEL, Armory.id("type92_infantry_gun_balu"));
        var held = original.copy();
        test.assertFalse(place(test, large, owner, held), "A partial obstruction in the northwest corner blocks placement");
        test.assertBlockPresent(Blocks.OAK_SLAB, edge);
        test.setBlock(edge, Blocks.AIR);
        test.assertTrue(place(test, large, owner, held) && held.isEmpty(), "A clear centered 3x3 costs one kit");
        var pos = test.absolutePos(large);
        var saved = level.getBlockEntity(pos).saveWithFullMetadata(level.registryAccess());
        level.removeBlockEntity(pos);
        level.setBlockEntity(BlockEntity.loadStatic(pos, level.getBlockState(pos), saved, level.registryAccess()));
        test.runAfterDelay(30, () -> {
            test.useBlock(corner, player);
            test.useBlock(edge, owner);
            test.assertTrue(player.isPassenger() && !owner.isPassenger(), "Only the smaller station is ready");
            test.setBlock(corner.below(), Blocks.AIR);
            var drops = test.getEntities(EntityTypes.ITEM, POS, 2);
            test.assertTrue(!player.isPassenger() && drops.size() == 1 && ItemStack.matches(drum, drops.getFirst().getItem()),
                    "A missing corner releases the rider and returns one loaded kit");
            for (var cell : BlockPos.betweenClosed(POS, corner)) test.assertBlockPresent(Blocks.AIR, cell);
            owner.setShiftKeyDown(true);
        });
        for (int tick = 60; tick < 80; tick += 4) test.runAfterDelay(tick, () -> test.useBlock(edge, owner));
        test.runAfterDelay(80, () -> {
            test.useBlock(edge, owner);
            test.assertTrue(ItemStack.matches(owner.getMainHandItem(), original) && test.getEntities(EntityTypes.ITEM, large, 2).isEmpty(),
                    "Packing after a save retains the captured model, tier and balance");
            test.assertTrue(place(test, large, owner, owner.getMainHandItem()), "Packing cleared every cell");
            test.setBlock(edge, Blocks.BRICKS);
            var drops = test.getEntities(EntityTypes.ITEM, large, 2);
            test.assertTrue(drops.size() == 1 && ItemStack.matches(original, drops.getFirst().getItem()),
                    "Replacing a corner returns only the anchor's equipment");
            for (var cell : BlockPos.betweenClosed(edge, large.south().east()))
                test.assertBlockPresent(cell.equals(edge) ? Blocks.BRICKS : Blocks.AIR, cell);
            test.succeed();
        });
    }

    static EmplacementBlockEntity deployLarge(GameTestHelper test, BlockPos at, String name) {
        platform(test, at);
        var player = test.makeMockPlayer(GameType.SURVIVAL);
        player.snapTo(Vec3.atBottomCenterOf(test.absolutePos(at.west(2))));
        test.assertTrue(place(test, at, player, kit(name, 1)), "Cannot place " + name);
        return test.getBlockEntity(at, EmplacementBlockEntity.class);
    }

    static void shells(GameTestHelper test) {
        var level = test.getLevel();
        var old = ItemStack.CODEC.parse(level.registryAccess().createSerializationContext(JsonOps.INSTANCE),
                JsonParser.parseString("""
                        {"id":"beatjapgun:type89_discharger","count":2,"components":{"minecraft:custom_name":"Old kit"}}
                        """)).getOrThrow();
        var carrier = test.makeMockPlayer(GameType.SURVIVAL);
        carrier.snapTo(Vec3.atBottomCenterOf(test.absolutePos(POS.west(2))));
        test.setBlock(POS.below(), Blocks.STONE);
        test.assertTrue(place(test, POS, carrier, old) && old.getCount() == 1, "Deploy one from a legacy stack");
        var light = test.getBlockEntity(POS, EmplacementBlockEntity.class);
        var direct = deployLarge(test, POS.above(26), "pak36");
        var heavy = deployLarge(test, POS.above(11), "sfh18");
        var ground = POS.east(15).below();
        var upper = ground.above(11);
        // Verification tags use a pot for CRACKED and andesite for reinforced blocks.
        test.setBlock(ground, Blocks.DECORATED_POT);
        test.setBlock(ground.north(), Blocks.POLISHED_ANDESITE);
        test.setBlock(upper, Blocks.POLISHED_ANDESITE);
        test.setBlock(upper.south(2), Blocks.POLISHED_ANDESITE);
        test.setBlock(upper.west(4), Blocks.GLASS);
        test.runAfterDelay(31, () -> {
            var player = mount(test, POS);
            player.getInventory().setItem(2, new ItemStack(BuiltInRegistries.ITEM.getValue(Armory.id("type_89_discharger_round")), 2));
            EmplacementSeat.control(player, new Emplacements.Control(player.getVehicle().getId(), true));
        });
        test.runAfterDelay(61, () -> {
            var player = mount(test, POS.above(26));
            var cow = target(test, Vec3.atBottomCenterOf(direct.getBlockPos().east(9)));
            player.lookAt(Anchor.EYES, cow.getBoundingBox().getCenter());
            var aim = EmplacementAim.trace(player, direct);
            test.assertTrue(aim.valid() && aim.arc().isEmpty() && aim.hit() instanceof EntityHitResult,
                    "Direct fire needs no ground target");
            var events = new ArrayList<EmplacementImpactEvent>();
            Consumer<EmplacementImpactEvent> capture = events::add;
            NeoForge.EVENT_BUS.addListener(EmplacementImpactEvent.class, capture);
            try {
                EmplacementSeat.control(player, new Emplacements.Control(player.getVehicle().getId(), false));
            } finally {
                NeoForge.EVENT_BUS.unregister(capture);
            }
            test.assertTrue(events.size() == 1 && events.getFirst().radius == 4 && cow.getHealth() == 44
                    && cow.getLastDamageSource().is(DamageTypeTags.IS_EXPLOSION) && direct.rounds() == 0,
                    "One direct explosion, no gun bonus or second hit");
            player.stopRiding();
            test.runAfterDelay(1, () -> SuppressionChecks.effects(test, cow, 140, 26));
        });
        test.runAfterDelay(73, () -> {
            var player = light.operator();
            SuppressionChecks.fire(player, Vec3.atBottomCenterOf(test.absolutePos(ground.above())));
            test.assertTrue(light.equipment().getHoverName().getString().equals("Old kit") && light.rounds() == 0
                    && player.getInventory().countItem(light.kind.ammo()) == 1
                    && test.getBlockState(ground).getValue(BlockStateProperties.CRACKED),
                    "Legacy item keeps its name, consumes one round and cracks the struck fortification once");
            test.assertBlockPresent(Blocks.POLISHED_ANDESITE, ground.north());
            player.stopRiding();
            var gunner = mount(test, POS.above(11));
            var outer = target(test, Vec3.atBottomCenterOf(heavy.getBlockPos().south(2)));
            SuppressionChecks.fire(gunner, Vec3.atBottomCenterOf(test.absolutePos(upper.above())));
            test.assertTrue(outer.getHealth() < 200, "The outer damage band exceeds twice the block power");
            test.assertBlockPresent(Blocks.AIR, upper);
            test.assertBlockPresent(Blocks.AIR, upper.west(4));
            test.assertBlockPresent(Blocks.POLISHED_ANDESITE, upper.south(2));
            gunner.stopRiding();
            test.succeed();
        });
    }
}
