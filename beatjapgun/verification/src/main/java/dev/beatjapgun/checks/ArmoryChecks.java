package dev.beatjapgun.checks;

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.mojang.serialization.JsonOps;
import dev.beatjapgun.armory.*;
import dev.beatjapgun.enchant.GunEnchantment;
import dev.beatjapgun.industry.GunTierEffects;
import dev.beatjapgun.industry.MaterialTier;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.stream.Collectors;
import net.minecraft.commands.arguments.EntityAnchorArgument;
import net.minecraft.core.BlockPos;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.nbt.NbtOps;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.tags.TagKey;
import net.minecraft.world.InteractionHand;
import net.minecraft.resources.Identifier;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityTypes;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.ContainerInput;
import net.minecraft.world.inventory.ContainerLevelAccess;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.crafting.CraftingInput;
import net.minecraft.world.item.crafting.RecipeType;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.neoforged.fml.ModList;

final class ArmoryChecks {
    private static final InteractionHand HAND = InteractionHand.MAIN_HAND;
    private static final BlockPos TABLE = new BlockPos(0,1,0);

    static ItemStack craft(ServerLevel level, Item... items) {
        var grid = new ArrayList<ItemStack>();
        for (var item : items) grid.add(item == Items.AIR ? ItemStack.EMPTY : new ItemStack(item));
        while (grid.size() < 9) grid.add(ItemStack.EMPTY);
        var input = CraftingInput.of(3,3,grid);
        return level.recipeAccess().getRecipeFor(RecipeType.CRAFTING,input,level)
                .map(recipe -> recipe.value().assemble(input)).orElse(ItemStack.EMPTY);
    }

    private static WorkshopMenu open(GameTestHelper test, Player player) {
        test.setBlock(TABLE, Armory.WORKSHOP.get());
        player.setPos(test.absoluteVec(new Vec3(.5,2,.5)));
        return new WorkshopMenu(1,player.getInventory(),ContainerLevelAccess.create(test.getLevel(),test.absolutePos(TABLE)));
    }

    static void assembly(GameTestHelper test) {
        var level = test.getLevel();
        Item i=Items.IRON_INGOT, c=Items.COPPER_INGOT, w=Items.OAK_PLANKS, p=Items.PAPER, a=Items.AIR;
        var craftedBlanks = Map.of(WeaponBody.C96,craft(level,c,p,a,i,c),
                WeaponBody.BAYI_CARBINE,craft(level,w,i,w,a,p,c));
        test.assertTrue(craft(level,i,c,i,w,Items.CRAFTING_TABLE,w,w,a,w).is(Armory.WORKSHOP_ITEM.get()), "Workshop recipe");
        Item n = Items.IRON_NUGGET, g = Items.GUNPOWDER;
        var rifleAmmo = craft(level,c,g,n,a,g,g,n,g,c);
        var pistolAmmo = craft(level,c,g,a,g,n,a,n);
        test.assertTrue(rifleAmmo.is(Armory.RIFLE_AMMO.get()) && rifleAmmo.getCount() == 16
                && pistolAmmo.is(Armory.PISTOL_AMMO.get()) && pistolAmmo.getCount() == 16, "Two hand-crafted ammo recipes");
        Item legacy = Armory.LEGACY_ROUND.get();
        var convertedRifle = craft(level,legacy);
        var convertedPistol = craft(level,legacy,a,a,legacy);
        test.assertTrue(convertedRifle.is(Armory.RIFLE_AMMO.get()) && convertedRifle.getCount() == 1
                && convertedPistol.is(Armory.PISTOL_AMMO.get()) && convertedPistol.getCount() == 4
                && craft(level,legacy,legacy).isEmpty(), "Legacy ammo converts singly or in a vertical pair");
        test.assertTrue(craft(level,n,Items.REDSTONE).isEmpty(), "Legacy rounds no longer have a recipe");
        var parts = List.of(craft(level,p,Items.DYE.yellow(),a,Items.DYE.green(),Items.LEATHER),
                craft(level,c,i,a,a,Items.LEATHER), craft(level,Items.GLASS_PANE,c,a,a,Items.AMETHYST_SHARD),
                craft(level,a,Items.IRON_NUGGET,a,c), craft(level,Items.STRING,Items.IRON_NUGGET,a,a,c));
        for (var part : List.of(WorkshopModule.BUDDY_PORTRAIT, WorkshopModule.EXTENDED_MAGAZINE, WorkshopModule.SCOPE,
                WorkshopModule.CALIBRATION_SCREW, WorkshopModule.QUICK_RELEASE))
            test.assertTrue(parts.get(part.ordinal()).is(Armory.module(part)), "Recipe for " + part);
        var player = test.makeMockPlayer(GameType.SURVIVAL);
        var menu = open(test,player);
        for (var body : WeaponBody.values()) {
            if (body.faction.equals("japan")) continue;
            var blank = craftedBlanks.get(body);
            if (blank == null) blank = new ItemStack(Armory.blank(body));
            else test.assertTrue(blank.is(Armory.blank(body)), "Unique blank recipe for " + body);
            player.getInventory().setItem(0,blank.copyWithCount(2));
            test.assertTrue(!menu.clickMenuButton(player,WorkshopMenu.ASSEMBLE), "Blank only in pack cannot make a gun");
            menu.clicked(WorkshopMenu.HOTBAR_START,0,ContainerInput.QUICK_MOVE,player);
            test.assertTrue(menu.body()==body && menu.workpiece().getCount()==1 &&
                    player.getInventory().getItem(0).getCount()==1, "Shift-click stages one blank");
            for (int index = 0; index < WorkshopMenu.MAX_SLOTS; index++) {
                var slot = menu.getSlot(WorkshopMenu.slotFor(index));
                test.assertTrue(slot.isActive() == (index < body.slotCount) && slot.y > menu.getSlot(0).y,
                        "Generic fitting slots below the blank on " + body);
                test.assertTrue(!slot.mayPlace(new ItemStack(Items.STICK)), "Only fittings accepted");
                for (var part : WorkshopModule.values())
                    test.assertTrue(slot.mayPlace(new ItemStack(Armory.module(part))) == (index < body.slotCount),
                            "Any fitting in every visible slot: " + body + "/" + part);
            }
            test.assertTrue(menu.clickMenuButton(player,WorkshopMenu.ASSEMBLE) &&
                    menu.getCarried().is(Armory.gun(body)) && menu.workpiece().isEmpty(), "Finished " + body);
            test.assertTrue(GunLoadout.of(menu.getCarried()).equals(GunLoadout.EMPTY), "Bare gun is available in any era");
            test.assertTrue(!menu.clickMenuButton(player,WorkshopMenu.ASSEMBLE), "Repeat packet cannot make a second gun");
            menu.clicked(WorkshopMenu.HOTBAR_START+1,0,ContainerInput.PICKUP,player);
            player.getInventory().setItem(1,ItemStack.EMPTY);
        }
        menu.clicked(WorkshopMenu.HOTBAR_START,0,ContainerInput.QUICK_MOVE,player);
        player.setPos(test.absoluteVec(new Vec3(100,2,0)));
        test.assertTrue(!menu.clickMenuButton(player,WorkshopMenu.ASSEMBLE) && menu.body()!=null,"Remote workshop access");
        test.succeed();
    }

    static void assembleParts(GameTestHelper test) {
        var player = test.makeMockPlayer(GameType.SURVIVAL);
        var menu = open(test, player);
        stageWorkshopPart(menu, player, Armory.GUN_BARREL.toStack());
        stageWorkshopPart(menu, player, Armory.GUN_RECEIVER.toStack());
        test.assertTrue(!menu.clickMenuButton(player, WorkshopMenu.makeBlankButton(WeaponBody.NAMBU_TYPE14)),
                "A barrel and receiver cannot assemble a Japanese pistol blank");
        stageWorkshopPart(menu, player, Armory.GUN_STOCK.toStack());
        test.assertTrue(!menu.clickMenuButton(player, WorkshopMenu.makeBlankButton(WeaponBody.TYPE_38))
                        && menu.getCarried().isEmpty(),
                "A barrel, receiver and stock cannot assemble a Japanese rifle blank");
        WorkshopEmplacementChecks.check(test, player, menu);
        test.assertTrue(menu.clickMenuButton(player, WorkshopMenu.makeBlankButton(WeaponBody.HANYANG_88))
                        && menu.getCarried().is(Armory.blank(WeaponBody.HANYANG_88)) && menu.getCarried().getCount() == 1
                        && menu.getSlot(WorkshopMenu.BARREL).getItem().isEmpty()
                        && menu.getSlot(WorkshopMenu.RECEIVER).getItem().isEmpty()
                        && menu.getSlot(WorkshopMenu.STOCK).getItem().isEmpty(),
                "Assembling one Hanyang blank consumes exactly the three staged parts");
        menu.clicked(WorkshopMenu.HOTBAR_START, 0, ContainerInput.PICKUP, player);

        for (int i = 0; i < 3; i++) menu.clickMenuButton(player, WorkshopMenu.PREVIOUS_BLANK);
        stageWorkshopPart(menu, player, Armory.GUN_BARREL.toStack());
        stageWorkshopPart(menu, player, Armory.GUN_RECEIVER.toStack());
        stageWorkshopPart(menu, player, Armory.GUN_STOCK.toStack());
        test.assertTrue(menu.clickMenuButton(player, WorkshopMenu.makeBlankButton(WeaponBody.C96))
                        && menu.getCarried().is(Armory.blank(WeaponBody.C96))
                        && menu.getSlot(WorkshopMenu.STOCK).getItem().getCount() == 1,
                "A C96 blank does not consume a staged stock");
        menu.clicked(WorkshopMenu.HOTBAR_START + 1, 0, ContainerInput.PICKUP, player);

        menu.clickMenuButton(player, WorkshopMenu.NEXT_BLANK);
        stageWorkshopPart(menu, player, Armory.GUN_BARREL.toStack());
        var receiver = Armory.GUN_RECEIVER.toStack();
        receiver.set(Armory.BLUEPRINT_GUN.get(), WeaponBody.CZECH_ZB26.id());
        stageWorkshopPart(menu, player, receiver);
        test.assertTrue(!menu.clickMenuButton(player, WorkshopMenu.makeBlankButton(WeaponBody.BERGMANN_MP18)),
                "The ZB receiver cannot assemble an MP18 blank");
        menu.clickMenuButton(player, WorkshopMenu.NEXT_BLANK);
        test.assertTrue(menu.clickMenuButton(player, WorkshopMenu.makeBlankButton(WeaponBody.CZECH_ZB26))
                        && menu.getCarried().is(Armory.blank(WeaponBody.CZECH_ZB26)),
                "The same receiver assembles a ZB blank when the selected blueprint matches");
        test.succeed();
    }

    private static void stageWorkshopPart(WorkshopMenu menu, Player player, ItemStack part) {
        player.getInventory().setItem(8, part);
        menu.clicked(WorkshopMenu.HOTBAR_START + 8, 0, ContainerInput.QUICK_MOVE, player);
    }

    static void legacySaves(GameTestHelper test) {
        test.assertTrue(ModList.get().isLoaded("beatjap") == Boolean.getBoolean("beatjapgun.withBeatjap"),
                "Verify save conversion with the requested set of release JARs");
        var level = test.getLevel();
        var player = test.makeMockPlayer(GameType.SURVIVAL);
        var saveOps = level.registryAccess().createSerializationContext(JsonOps.INSTANCE);
        var prototype = ItemStack.CODEC.parse(saveOps, JsonParser.parseString("""
                {"id":"beatjap:pistol","count":1,"components":{"beatjap:gun_parts":{
                "frame":"iron","grip":"copper","core":"gold"},"minecraft:max_damage":160,"minecraft:damage":80,
                "minecraft:use_cooldown":{"seconds":0.4,"cooldown_group":"beatjap:firearms"}}}
                """)).getOrThrow();
        test.assertTrue(prototype.is(Armory.gun(WeaponBody.C96)), "Old pistol ID loads as C96");
        prototype.getItem().inventoryTick(prototype, level, player, null);
        test.assertTrue(prototype.getMaxDamage()==WeaponBody.C96.durability && prototype.getDamageValue()==72 &&
                !prototype.has(DataComponents.USE_COOLDOWN), "Prototype keeps wear and acquires body stats");
        var oldPart = ItemStack.CODEC.parse(saveOps, JsonParser.parseString("""
                {"id":"beatjap:gold_grip","count":3}
                """)).getOrThrow();
        test.assertTrue(oldPart.is(Items.GOLD_INGOT) && oldPart.getCount()==3, "Old parts return as ingots");

        var oldItems = new ArrayList<Item>(List.of(Armory.LEGACY_ROUND.get(), Armory.WORKSHOP_ITEM.get()));
        for (var body : List.of(WeaponBody.C96, WeaponBody.BAYI_CARBINE, WeaponBody.TYPE_38, WeaponBody.TYPE_100)) {
            oldItems.add(Armory.gun(body));
            if (Armory.blank(body) != null) oldItems.add(Armory.blank(body));
        }
        oldItems.add(Armory.module(WorkshopModule.SCOPE));
        oldItems.add(Armory.module(WorkshopModule.EXTENDED_MAGAZINE));
        for (var item : oldItems) {
            var canonical = BuiltInRegistries.ITEM.getKey(item);
            var stored = new JsonObject();
            stored.addProperty("id", "beatjap:" + canonical.getPath());
            var decoded = ItemStack.CODEC.parse(saveOps, stored).getOrThrow();
            test.assertTrue(decoded.is(item) && canonical.getNamespace().equals("beatjapgun"), "Moved item " + canonical);
        }
        var migratedItems = Map.of(
                Armory.blank(WeaponBody.ZHONGZHENG_RIFLE), List.of("beatjapgun:type_38_blank", "beatjapgun:type_99_rifle_blank", "beatjap:type_38_blank"),
                Armory.blank(WeaponBody.BERGMANN_MP18), List.of("beatjapgun:type_100_blank", "beatjap:type_100_blank"),
                Armory.blank(WeaponBody.C96), List.of("beatjapgun:nambu_type14_blank"),
                Armory.blank(WeaponBody.CZECH_ZB26), List.of("beatjapgun:type_11_lmg_blank", "beatjapgun:type_96_lmg_blank"),
                Armory.RIFLE_AMMO.get(), List.of("beatjapgun:ammo_792x57_mauser", "beatjapgun:ammo_65x50_arisaka"),
                Armory.PISTOL_AMMO.get(), List.of("beatjapgun:ammo_763_mauser", "beatjapgun:ammo_8x22_nambu", "beatjapgun:ammo_45_acp"));
        for (var entry : migratedItems.entrySet()) {
            for (String oldId : entry.getValue()) {
                var stored = new JsonObject();
                stored.addProperty("id", oldId);
                stored.addProperty("count", 3);
                var decoded = ItemStack.CODEC.parse(saveOps, stored).getOrThrow();
                test.assertTrue(decoded.is(entry.getKey()) && decoded.getCount() == 3, "Migrated item " + oldId);
            }
        }
        for (String path : List.of("bergmann_mp18", "bergmann_mp18_blank", "maxim_type24", "bayonet", "rifle_round", "pistol_round")) {
            var stored = new JsonObject();
            stored.addProperty("id", "beatjap:" + path);
            test.assertTrue(ItemStack.CODEC.parse(saveOps, stored).error().isPresent(), "No old alias for " + path);
        }

        var loaded = ItemStack.CODEC.parse(saveOps, JsonParser.parseString("""
                {"id":"beatjap:type_100","count":1,"components":{
                "beatjap:loadout":{"rounds":21,"modules":["ember_rune","scope","echo_seal","extended_magazine"]},
                "minecraft:damage":9,"minecraft:custom_model_data":{"flags":[true,true]}}}
                """)).getOrThrow();
        var state = GunLoadout.of(loaded);
        test.assertTrue(loaded.is(Armory.gun(WeaponBody.TYPE_100)) && state.rounds()==21 &&
                state.capacity(WeaponBody.TYPE_100)==45 && loaded.getDamageValue()==9 &&
                state.installed(0)==WorkshopModule.SCOPE && state.installed(1)==WorkshopModule.EXTENDED_MAGAZINE && state.fittings().size()==2 &&
                state.fittings().stream().allMatch(fitting -> fitting.tier() == MaterialTier.FACTORY) &&
                loaded.get(DataComponents.CUSTOM_MODEL_DATA).flags().equals(List.of(true,true)), "Loaded 0.3.0 equipment");
        var resaved = ItemStack.CODEC.encodeStart(saveOps,loaded).getOrThrow().getAsJsonObject();
        test.assertTrue(resaved.get("id").getAsString().equals("beatjapgun:type_100") &&
                resaved.getAsJsonObject("components").has("beatjapgun:loadout"), "Canonical IDs on next save");
        test.assertTrue(resaved.getAsJsonObject("components").getAsJsonObject("beatjapgun:loadout").has("slots"), "New indexed save");
        var bayi = ItemStack.CODEC.parse(saveOps, JsonParser.parseString("""
                {"id":"beatjapgun:bayi_carbine","count":1,"components":{
                "beatjapgun:loadout":{"rounds":6,"slots":[{"slot":1,"part":"scope"}]}}}
                """)).getOrThrow();
        test.assertTrue(GunLoadout.of(bayi).fittings().equals(List.of(new GunLoadout.Fitting(1, WorkshopModule.SCOPE, MaterialTier.FACTORY))),
                "Indexed loadout without a tier keeps the factory fitting in its original slot");
        int reserve = player.getInventory().countItem(Armory.RIFLE_AMMO.get());
        bayi.getItem().inventoryTick(bayi, level, player, null);
        bayi.getItem().inventoryTick(bayi, level, player, null);
        var model = bayi.get(DataComponents.CUSTOM_MODEL_DATA);
        test.assertTrue(model.flags().equals(List.of(true, false)) && model.strings().get(1 + WorkshopModule.SCOPE.ordinal()).equals("factory"),
                "Legacy fitted gun refreshes its model data");
        test.assertTrue(GunLoadout.of(bayi).rounds()==5 && player.getInventory().countItem(Armory.RIFLE_AMMO.get())==reserve+1,
                "Bayi capacity migration refunds exactly one existing round");
        var thompson = new ItemStack(Armory.gun(WeaponBody.THOMPSON_M1928));
        thompson.enchant(level.registryAccess().lookupOrThrow(Registries.ENCHANTMENT).getOrThrow(GunEnchantment.EXTENDED_FEED.key), 2);
        for (int slot = 0; slot < WeaponBody.THOMPSON_M1928.slotCount; slot++)
            GunLoadout.of(thompson).changeModule(thompson, WeaponBody.THOMPSON_M1928, slot, WorkshopModule.EXTENDED_MAGAZINE);
        var expanded = GunLoadout.of(thompson);
        expanded.setRounds(thompson, expanded.capacity(WeaponBody.THOMPSON_M1928, thompson));
        var savedThompson = ItemStack.CODEC.parse(saveOps, ItemStack.CODEC.encodeStart(saveOps, thompson).getOrThrow()).getOrThrow();
        test.assertTrue(GunLoadout.of(savedThompson).rounds()==150, "Three magazines and extended feed survive saving");
        savedThompson.remove(DataComponents.ENCHANTMENTS);
        int pistolReserve = player.getInventory().countItem(Armory.PISTOL_AMMO.get());
        savedThompson.getItem().inventoryTick(savedThompson, level, player, null);
        savedThompson.getItem().inventoryTick(savedThompson, level, player, null);
        test.assertTrue(GunLoadout.of(savedThompson).rounds()==125
                && player.getInventory().countItem(Armory.PISTOL_AMMO.get())==pistolReserve+25,
                "Losing extended feed refunds only the excess, once");
        for (String namespace : List.of("beatjap", "beatjapgun")) {
            var retired = new JsonObject();
            retired.addProperty("id", namespace + ":venom_rune");
            retired.addProperty("count", 5);
            var material = ItemStack.CODEC.parse(saveOps, retired).getOrThrow();
            test.assertTrue(material.is(Items.SPIDER_EYE) && material.getCount()==5, "Retired loose fitting returns as material");
        }
        var factory = level.palettedContainerFactory();
        var section = factory.createForBlockStates();
        section.set(2, 3, 4, Armory.WORKSHOP.get().defaultBlockState());
        var codec = factory.blockStatesContainerCodec();
        String oldChunk = codec.encodeStart(saveOps, section).getOrThrow().toString()
                .replace("beatjapgun:workshop", "beatjap:workshop");
        test.assertTrue(oldChunk.contains("beatjap:workshop"), "Chunk fixture contains the old block ID");
        var restored = codec.parse(saveOps, JsonParser.parseString(oldChunk)).getOrThrow();
        test.assertTrue(restored.get(2, 3, 4).is(Armory.WORKSHOP.get()) &&
                codec.encodeStart(saveOps, restored).getOrThrow().toString().contains("beatjapgun:workshop"),
                "Legacy chunk palette preserves the placed workshop and position");
        test.succeed();
    }

    @SuppressWarnings("removal")
    static void fittings(GameTestHelper test) {
        var player = test.makeMockServerPlayerInLevel();
        GameType.SURVIVAL.updatePlayerAbilities(player.getAbilities());
        var menu = open(test,player);
        int hotbar = WorkshopMenu.HOTBAR_START;
        var inv = player.getInventory();
        var body = WeaponBody.TYPE_100;
        var scope = Armory.module(WorkshopModule.SCOPE);
        var extension = Armory.module(WorkshopModule.EXTENDED_MAGAZINE);
        int first=WorkshopMenu.slotFor(0), second=WorkshopMenu.slotFor(1), third=WorkshopMenu.slotFor(2), fourth=WorkshopMenu.slotFor(3);
        inv.setItem(0,new ItemStack(Armory.gun(body)));
        inv.setItem(1,new ItemStack(scope,2));
        inv.setItem(2,new ItemStack(extension,2));
        inv.setItem(3,new ItemStack(Armory.module(WorkshopModule.BUDDY_PORTRAIT)));
        inv.setItem(4,new ItemStack(Armory.module(WorkshopModule.CALIBRATION_SCREW)));
        menu.clicked(hotbar,0,ContainerInput.QUICK_MOVE,player);
        menu.clicked(hotbar+1,0,ContainerInput.PICKUP,player);
        menu.clicked(fourth,0,ContainerInput.PICKUP,player);
        test.assertTrue(menu.getCarried().getCount()==1 && !menu.clickMenuButton(player,WorkshopMenu.ASSEMBLE),
                "One item per slot and occupied cursor protected");
        menu.clicked(hotbar+1,0,ContainerInput.PICKUP,player);
        menu.clicked(hotbar+2,0,ContainerInput.QUICK_MOVE,player);
        menu.clicked(hotbar+3,0,ContainerInput.QUICK_MOVE,player);
        menu.clicked(hotbar+4,0,ContainerInput.QUICK_MOVE,player);
        test.assertTrue(menu.fitting(0)==WorkshopModule.EXTENDED_MAGAZINE && menu.fitting(1)==WorkshopModule.EXTENDED_MAGAZINE
                && menu.fitting(2)==WorkshopModule.BUDDY_PORTRAIT && menu.fitting(3)==WorkshopModule.SCOPE
                && inv.getItem(4).getCount()==1,"Repeated modules, physical positions and full board");
        test.assertTrue(menu.clickMenuButton(player,WorkshopMenu.ASSEMBLE), "Retrieve the refitted Japanese gun");
        var gun = menu.getCarried();
        test.assertTrue(GunLoadout.of(gun).capacity(body)==60 && inv.countItem(extension)==0, "Both expansions applied");
        gun.enchant(test.getLevel().registryAccess().lookupOrThrow(Registries.ENCHANTMENT).getOrThrow(GunEnchantment.EXTENDED_FEED.key), 2);
        GunLoadout.of(gun).setRounds(gun,67);
        gun.setDamageValue(9);
        menu.clicked(0,0,ContainerInput.PICKUP,player);
        gun = menu.workpiece();
        menu.clicked(second,0,ContainerInput.QUICK_MOVE,player);
        menu.clicked(second,0,ContainerInput.QUICK_MOVE,player);
        test.assertTrue(inv.countItem(extension)==1 && GunLoadout.of(gun).rounds()==60 &&
                inv.countItem(Armory.PISTOL_AMMO.get())==7 && menu.fitting(1)==null && menu.fitting(3)==WorkshopModule.SCOPE,
                "Removing a magazine preserves extended feed and refunds only the seven excess rounds");
        menu.clicked(hotbar+4,0,ContainerInput.PICKUP,player);
        menu.clicked(third,0,ContainerInput.PICKUP,player);
        test.assertTrue(menu.getCarried().is(Armory.module(WorkshopModule.BUDDY_PORTRAIT)) &&
                GunLoadout.of(gun).installed(2)==WorkshopModule.CALIBRATION_SCREW, "Swap unlike parts in the same slot");
        menu.clicked(hotbar+4,0,ContainerInput.PICKUP,player);
        var ops = test.getLevel().registryAccess().createSerializationContext(NbtOps.INSTANCE);
        var restored = ItemStack.CODEC.parse(ops,ItemStack.CODEC.encodeStart(ops,gun).getOrThrow()).getOrThrow();
        test.assertTrue(ItemStack.isSameItemSameComponents(gun,restored) && gun.getDamageValue()==9,"Refit round trip");
        menu.removed(player);
        test.assertTrue(inv.countItem(Armory.gun(body))==1 && inv.countItem(scope)==1, "Closing refit returns only the gun");

        menu = open(test,player);
        menu.setCarried(new ItemStack(Armory.blank(WeaponBody.BERGMANN_MP18)));
        menu.clicked(0,0,ContainerInput.PICKUP,player);
        menu.clicked(hotbar+1,0,ContainerInput.QUICK_MOVE,player);
        menu.setCarried(new ItemStack(Armory.blank(WeaponBody.HANYANG_88)));
        menu.clicked(0,0,ContainerInput.PICKUP,player);
        test.assertTrue(menu.body()==WeaponBody.HANYANG_88 && !menu.getSlot(first).hasItem() && inv.countItem(scope)==1,
                "Changing workpieces refunds uncommitted fittings");
        menu.clicked(hotbar+5,0,ContainerInput.PICKUP,player);
        menu.clicked(hotbar+1,0,ContainerInput.QUICK_MOVE,player);
        menu.setCarried(new ItemStack(extension));
        menu.clicked(second,0,ContainerInput.PICKUP,player);
        test.assertTrue(menu.getCarried().is(extension) && !menu.getSlot(second).hasItem(),"Inactive slot rejects clicks");
        menu.removed(player);
        test.assertTrue(inv.countItem(Armory.blank(WeaponBody.HANYANG_88))==1 && inv.countItem(scope)==1
                && inv.countItem(extension)==2, "Cancelling returns all loose items");
        test.getLevel().getServer().getPlayerList().remove(player);
        test.succeed();
    }

    @SuppressWarnings("removal")
    static void ammoClasses(GameTestHelper test) {
        assertAmmoTag(test, "ammo/rifle", Set.of("rifle_ammo", "mauser_5_round_clip", "arisaka_5_round_clip", "zb26_magazine"));
        assertAmmoTag(test, "ammo/pistol", Set.of("pistol_ammo", "thompson_50_round_drum"));
        var player = test.makeMockServerPlayerInLevel();
        GameType.SURVIVAL.updatePlayerAbilities(player.getAbilities());
        player.setNoGravity(true);
        player.setPos(test.absoluteVec(new Vec3(.5,2,.5)));
        test.onEachTick(player::doTick);
        var inventory = player.getInventory();
        inventory.add(Armory.LEGACY_ROUND.toStack(2));
        for (var body : WeaponBody.values()) {
            var stack = new ItemStack(Armory.gun(body));
            boolean rifle = switch (body.type) {
                case BOLT_ACTION_RIFLE, LIGHT_MACHINE_GUN -> true;
                case PISTOL, SUBMACHINE_GUN -> false;
            };
            test.assertTrue(stack.is(Armory.USES_RIFLE_AMMO) == rifle && stack.is(Armory.USES_PISTOL_AMMO) != rifle
                    && Armory.ammoFor(stack) == (rifle ? Armory.RIFLE_AMMO.get() : Armory.PISTOL_AMMO.get()),
                    "Exactly the expected ammo tag on " + body);
            test.assertTrue(Armory.hasReserve(player, stack), "Legacy rounds are valid reserves for " + body);
        }

        inventory.clearContent();
        var rifle = new ItemStack(Armory.gun(WeaponBody.TYPE_38));
        var enchants = test.getLevel().registryAccess().lookupOrThrow(Registries.ENCHANTMENT);
        rifle.enchant(enchants.getOrThrow(GunEnchantment.QUICK_HANDS.key), 2);
        rifle.enchant(enchants.getOrThrow(GunEnchantment.EXTENDED_FEED.key), 2);
        player.setItemInHand(HAND, rifle);
        inventory.add(Armory.PISTOL_AMMO.toStack(8));
        var clip = BuiltInRegistries.ITEM.getOptional(Armory.id("arisaka_5_round_clip")).orElseThrow();
        inventory.setItem(12, new ItemStack(clip, 2));
        test.assertFalse(HistoricGun.startReload(player, HAND), "A rifle cannot reload with pistol ammo or a tagged clip");
        inventory.add(Armory.RIFLE_AMMO.toStack(8));
        inventory.add(Armory.LEGACY_ROUND.toStack(2));
        test.assertTrue(GunLoadout.of(rifle).reloadTicks(WeaponBody.TYPE_38, rifle, player) == 15
                && HistoricGun.startReload(player, HAND), "Round 30 x .65 x .76 only once");
        test.runAfterDelay(13, () -> test.assertTrue(GunLoadout.of(rifle).rounds() == 0,
                "Carrying two clips cannot stack the reload bonus"));
        test.runAfterDelay(16, () -> {
            test.assertTrue(GunLoadout.of(rifle).rounds() == 8 && inventory.countItem(Armory.RIFLE_AMMO.get()) == 2
                    && inventory.countItem(Armory.LEGACY_ROUND.get()) == 0 && inventory.countItem(Armory.PISTOL_AMMO.get()) == 8
                    && inventory.countItem(clip) == 2, "Faster rifle reload takes legacy rounds first and keeps clips and pistol ammo");
            var fitted = GunLoadout.of(rifle).changeModule(rifle, WeaponBody.TYPE_38, 0, WorkshopModule.QUICK_RELEASE, MaterialTier.STAR);
            test.assertTrue(fitted.reloadTicks(WeaponBody.TYPE_38, rifle, player) == 12,
                    "Quick hands, carried clips and quick release share the 40% floor");
            inventory.clearContent();
            player.setItemInHand(HAND, new ItemStack(Armory.gun(WeaponBody.C96)));
            inventory.setItem(1, new ItemStack(clip));
            inventory.add(Armory.LEGACY_ROUND.toStack(2));
            test.assertTrue(HistoricGun.startReload(player, HAND), "Pistol reloads with only legacy rounds");
        });
        test.runAfterDelay(37, () -> test.assertTrue(GunLoadout.of(player.getMainHandItem()).rounds() == 0,
                "A rifle clip cannot speed up a pistol reload"));
        test.runAfterDelay(60, () -> {
            test.assertTrue(GunLoadout.of(player.getMainHandItem()).rounds() == 2 && inventory.countItem(Armory.LEGACY_ROUND.get()) == 0,
                    "Pistol loads and consumes its legacy reserve");
            test.getLevel().getServer().getPlayerList().remove(player);
            test.succeed();
        });
    }

    private static void assertAmmoTag(GameTestHelper test, String path, Set<String> items) {
        var tag = TagKey.create(Registries.ITEM, Armory.id(path));
        var members = test.getLevel().registryAccess().lookupOrThrow(Registries.ITEM).getOrThrow(tag).stream()
                .map(holder -> BuiltInRegistries.ITEM.getKey(holder.value())).collect(Collectors.toSet());
        test.assertTrue(items.stream().map(Armory::id).collect(Collectors.toSet()).equals(members), "Classification tag " + path);
    }

    @SuppressWarnings("removal")
    static void cycle(GameTestHelper test) {
        var player = test.makeMockServerPlayerInLevel();
        var level = test.getLevel();
        GameType.SURVIVAL.updatePlayerAbilities(player.getAbilities());
        // The embedded connection has no game network loop to tick its server player.
        test.onEachTick(player::doTick);
        player.setNoGravity(true);
        player.setPos(test.absoluteVec(new Vec3(.5,2,.5)));
        var gun = new ItemStack(Armory.gun(WeaponBody.TYPE_100));
        player.setItemInHand(HAND,gun);
        player.getInventory().add(Armory.PISTOL_AMMO.toStack(6));
        test.assertTrue(!shoot(player), "Empty gun cannot fire");
        test.assertTrue(HistoricGun.startReload(player,HAND) && !HistoricGun.startReload(player,HAND), "Reload must start once");
        player.setItemInHand(HAND,ItemStack.EMPTY);
        var target = test.spawnWithNoFreeWill(EntityTypes.COW,new BlockPos(0,2,4));
        target.setNoGravity(true);
        target.getAttribute(Attributes.MAX_HEALTH).setBaseValue(40);
        target.setHealth(40);
        target.getAttribute(Attributes.KNOCKBACK_RESISTANCE).setBaseValue(1);
        float health = target.getHealth();
        test.runAfterDelay(3,() -> {
            test.assertTrue(player.getInventory().countItem(Armory.PISTOL_AMMO.get())==6 && GunLoadout.of(gun).rounds()==0,
                    "Cancelled reload consumed stock");
            player.setItemInHand(HAND,gun);
            test.assertTrue(HistoricGun.startReload(player,HAND), "Restart reload");
        });
        test.runAfterDelay(34, () -> test.assertTrue(GunLoadout.of(gun).rounds() == 0,
                "Ordinary ammunition does not shorten a reload"));
        test.runAfterDelay(39,() -> {
            test.assertTrue(GunLoadout.of(gun).rounds()==6 && player.getInventory().countItem(Armory.PISTOL_AMMO.get())==0,
                    "Partial reload with six rounds");
            test.setBlock(new BlockPos(0,2,2),Blocks.STONE);
            test.setBlock(new BlockPos(0,3,2),Blocks.STONE);
            player.lookAt(EntityAnchorArgument.Anchor.EYES,target.getBoundingBox().getCenter());
            test.assertTrue(player.gameMode.useItem(player,level,gun,HAND).consumesAction() && player.isUsingItem()
                    && GunLoadout.of(gun).rounds()==6, "Iron sights aim without firing");
            test.assertTrue(shoot(player), "Unscoped gun fires from the attack request");
            test.assertTrue(target.getHealth()==health && GunLoadout.of(gun).rounds()==5,"Cover blocks shots");
            test.setBlock(new BlockPos(0,2,2),Blocks.AIR);
            test.setBlock(new BlockPos(0,3,2),Blocks.AIR);
        });
        for (int tick : new int[]{45, 48, 51, 54, 57})
            test.runAfterDelay(tick, () -> test.assertTrue(shoot(player), "Left-click fire while aiming"));
        test.runAfterDelay(50, () -> test.assertTrue(target.getHealth() <= health - 2 * WeaponBody.TYPE_100.damage,
                "Two consecutive hits must each apply body damage"));
        test.runAfterDelay(65,() -> {
            test.assertTrue(GunLoadout.of(gun).rounds()==0 && gun.getDamageValue()==6 && player.isUsingItem(),
                    "Empty magazine keeps aiming and every shot wears the gun");
            player.stopUsingItem();
            var quick = new ItemStack(Armory.gun(WeaponBody.TYPE_100));
            var load = GunLoadout.of(quick).changeModule(quick,WeaponBody.TYPE_100,0,WorkshopModule.QUICK_RELEASE);
            load.setRounds(quick,1);
            player.setItemInHand(HAND,quick);
            player.getInventory().add(Armory.PISTOL_AMMO.toStack(2));
            var drum = BuiltInRegistries.ITEM.getValue(Armory.id("thompson_50_round_drum"));
            player.setItemInHand(InteractionHand.OFF_HAND, new ItemStack(drum));
            test.assertTrue(shoot(player) && GunLoadout.of(quick).rounds()==0 && load.reloadTicks(WeaponBody.TYPE_100)==26,
                    "Quick release starts after the last hip-fired round");
            test.assertTrue(player.getOffhandItem().is(drum), "Offhand drum is reusable");
            player.setItemInHand(InteractionHand.OFF_HAND, ItemStack.EMPTY);
        });
        test.runAfterDelay(77,() -> test.assertTrue(player.getInventory().countItem(Armory.PISTOL_AMMO.get())==2,
                "Auto reload takes time and reserves are charged on completion"));
        test.runAfterDelay(83,() -> test.assertTrue(GunLoadout.of(player.getMainHandItem()).rounds()==2,
                "Auto reload uses the offhand bonus captured at the start"));
        for (int tick : new int[]{94, 97})
            test.runAfterDelay(tick, () -> test.assertTrue(shoot(player), "Attack requests resume after automatic reload"));
        test.runAfterDelay(100,() -> {
            var quick = player.getMainHandItem();
            test.assertTrue(GunLoadout.of(quick).rounds()==0 && quick.getDamageValue()==3
                    && player.getInventory().countItem(Armory.PISTOL_AMMO.get())==0, "Automatic reload consumes only the available reserve");
            level.getServer().getPlayerList().remove(player);
            test.succeed();
        });
    }

    @SuppressWarnings("removal")
    static void scopedFittings(GameTestHelper test) {
        var level = test.getLevel();
        var player = test.makeMockServerPlayerInLevel();
        GameType.SURVIVAL.updatePlayerAbilities(player.getAbilities());
        test.onEachTick(player::doTick);
        player.setNoGravity(true);
        player.setPos(test.absoluteVec(new Vec3(.5,18,.5)));
        var target = test.spawnWithNoFreeWill(EntityTypes.COW, new BlockPos(0,18,24));
        target.setNoGravity(true);
        target.getAttribute(Attributes.MAX_HEALTH).setBaseValue(20);
        target.setHealth(20);
        target.getAttribute(Attributes.KNOCKBACK_RESISTANCE).setBaseValue(1);
        float initialHealth = target.getHealth();
        var body = WeaponBody.C96;
        var gun = new ItemStack(Armory.gun(body));
        var state = GunLoadout.of(gun).changeModule(gun,body,1,WorkshopModule.SCOPE);
        state.setRounds(gun,2);
        player.setItemInHand(HAND,gun);
        player.lookAt(EntityAnchorArgument.Anchor.EYES,target.getBoundingBox().getCenter());
        player.gameMode.useItem(player,level,gun,HAND);
        test.assertTrue(player.isUsingItem() && GunLoadout.of(gun).rounds()==2,"Use alone aims without firing");
        test.assertTrue(shoot(player) && !shoot(player)
                && target.getHealth()==initialHealth,"Base range and cooldown are authoritative");
        var calibrated = GunLoadout.of(gun).changeModule(gun,body,0,WorkshopModule.CALIBRATION_SCREW);
        test.assertTrue(calibrated.range(body)==27.5, "Range gain keeps fractional blocks");
        test.runAfterDelay(9,() -> {
            player.lookAt(EntityAnchorArgument.Anchor.EYES,target.getBoundingBox().getCenter());
            test.assertTrue(shoot(player) && target.getHealth()<initialHealth && target.getHealth()>initialHealth-body.damage,
                    "Calibration reaches the distant target with falloff");
            test.assertTrue(player.isUsingItem() && !shoot(player),"Empty aimed gun cannot fire");
            var portrait = GunLoadout.of(gun).changeModule(gun,body,0,WorkshopModule.BUDDY_PORTRAIT);
            test.assertTrue(portrait.damage(body,player,gun,target,24)==body.damage, "Neutral mob receives ordinary damage");
            var soldierType = BuiltInRegistries.ENTITY_TYPE.getOptional(Identifier.fromNamespaceAndPath("beatjap","japanese_soldier"));
            test.assertTrue(soldierType.isPresent()==ModList.get().isLoaded("beatjap"), "Optional faction integration");
            soldierType.ifPresent(type -> {
                var soldier = type.create(level, EntitySpawnReason.COMMAND);
                test.assertTrue(soldier != null && portrait.damage(body,player,gun,soldier,24)==body.damage*1.25F,
                        "Portrait boosts damage on the Beatjap faction");
            });
            var quick = GunLoadout.of(gun).changeModule(gun, body, 0, WorkshopModule.QUICK_RELEASE);
            quick.setRounds(gun, 1);
            player.getInventory().add(Armory.PISTOL_AMMO.toStack(2));
        });
        test.runAfterDelay(18,() -> {
            test.assertTrue(player.isUsingItem() && shoot(player), "Scoped and quick-release coexist");
        });
        test.runAfterDelay(40,() -> {
            test.assertTrue(GunLoadout.of(gun).rounds()==2 && player.isUsingItem(), "Holding aim reloads without firing");
            player.stopUsingItem();
            GunLoadout.of(gun).changeModule(gun,body,0,WorkshopModule.BUDDY_PORTRAIT);
            if (ModList.get().isLoaded("beatjap")) {
                var type = BuiltInRegistries.ENTITY_TYPE.getOptional(Identifier.fromNamespaceAndPath("beatjap","japanese_soldier")).orElseThrow();
                var soldier = (LivingEntity)type.create(level, EntitySpawnReason.COMMAND);
                soldier.setPos(test.absoluteVec(new Vec3(.5,18,2.5)));
                level.addFreshEntity(soldier);
                float health = soldier.getHealth();
                player.lookAt(EntityAnchorArgument.Anchor.EYES,soldier.getBoundingBox().getCenter());
                test.assertTrue(shoot(player) && soldier.getHealth()==health-1.25F*body.damage,
                        "Hip-fired portrait bonus applies to an actual Beatjap soldier");
                soldier.discard();
            } else {
                test.assertTrue(shoot(player), "Attack also fires a scoped gun from the hip");
            }
            level.getServer().getPlayerList().remove(player);
            test.succeed();
        });
    }

    @SuppressWarnings("removal")
    static void handling(GameTestHelper test) {
        var player = test.makeMockServerPlayerInLevel();
        GameType.SURVIVAL.updatePlayerAbilities(player.getAbilities());
        player.setNoGravity(true);
        player.setPos(test.absoluteVec(new Vec3(.5,12,.5)));
        test.onEachTick(player::doTick);
        var body = WeaponBody.TYPE_100;
        var gun = new ItemStack(Armory.gun(body));
        GunLoadout.EMPTY.changeModule(gun, body, 0, WorkshopModule.SLING)
                .changeModule(gun, body, 1, WorkshopModule.BIPOD, MaterialTier.GOLD).setRounds(gun, 3);
        var other = new ItemStack(Armory.gun(WeaponBody.C96));
        GunLoadout.EMPTY.setRounds(other, 1);
        var inventory = player.getInventory();
        player.setItemInHand(HAND, gun);
        inventory.setItem(1, other);
        test.assertTrue(shoot(player), "First equip has no raise delay");
        inventory.setSelectedSlot(1);
        test.assertFalse(shoot(player), "Switching before the next player tick still delays fire");
        test.runAfterDelay(3, () -> test.assertFalse(shoot(player), "The unmodified gun is still being raised"));
        test.runAfterDelay(4, () -> {
            test.assertTrue(shoot(player), "The factory raise takes four ticks");
            inventory.setSelectedSlot(0);
            test.assertFalse(shoot(player), "A sling shortens the delay without removing it");
        });
        test.runAfterDelay(6, () -> test.assertTrue(shoot(player), "A slung gun is ready after two ticks"));
        test.runAfterDelay(10, () -> {
            GunLoadout.of(gun).changeModule(gun, body, 2, WorkshopModule.BAYONET, MaterialTier.STAR);
            test.assertTrue(shoot(player), "Updating components in the selected slot does not restart raising");
            var target = test.spawnWithNoFreeWill(EntityTypes.COW, new Vec3(.5,12,2.5));
            target.getAttribute(Attributes.MAX_HEALTH).setBaseValue(40);
            target.setHealth(40);
            GunTierEffects.apply(gun, MaterialTier.STAR, test.getLevel().registryAccess());
            player.lookAt(EntityAnchorArgument.Anchor.EYES, target.getBoundingBox().getCenter());
            float health = target.getHealth();
            HistoricGun.melee(player);
            test.assertTrue(target.getHealth() == health - 19.5F, "Star bayonet ignores gun tier");
            target.discard();
            player.setShiftKeyDown(true);
        });
        test.runAfterDelay(16, () -> test.assertTrue(HistoricGun.recoilMultiplier(player, gun) == 1,
                "A bipod needs time to deploy"));
        test.runAfterDelay(19, () -> {
            test.assertTrue(HistoricGun.recoilMultiplier(player, gun) == .30F, "Gold bipod is ready before tick ten");
            player.setKnownMovement(new Vec3(.1, 0, 0));
            test.assertTrue(HistoricGun.recoilMultiplier(player, gun) == 1, "Movement immediately ends bracing");
            player.setKnownMovement(Vec3.ZERO);
            player.setShiftKeyDown(false);
            test.assertTrue(HistoricGun.recoilMultiplier(player, gun) == 1, "Standing immediately ends bracing");
            test.getLevel().getServer().getPlayerList().remove(player);
            test.succeed();
        });
    }

    private static boolean shoot(Player player) {
        return HistoricGun.shoot(player, player.getXRot(), player.getYRot(), false);
    }

    static void shotDamage(GameTestHelper test) {
        var box = new AABB(0, 0, 0, 1, 2, 1);
        boolean body = GunCombat.isHeadshot(box, 1.49), head = GunCombat.isHeadshot(box, 1.5);
        var none = GunCombat.HelmetImpact.NONE;
        float capped = (float) GunTierEffects.bodyDamage(WeaponBody.TYPE_99_RIFLE, MaterialTier.STAR, .5);
        test.assertTrue(!body && head && GunCombat.damage(capped, 30, 50, body, false, none)==37
                && GunCombat.damage(capped, 30, 50, head, false, none)==74, "Top quarter doubles damage after the torso cap");
        test.assertTrue(GunCombat.damage(10, 40, 50, body, false, none)==8
                && GunCombat.damage(10, 50, 50, body, false, none)==6
                && GunCombat.damage(10, 51, 50, body, false, none)==0, "Linear falloff and range limit");
        test.assertTrue(GunCombat.damage(10, 30, 50, head, false, GunCombat.HelmetImpact.STOPPED)==12.5F
                && GunCombat.damage(5, 12, 22, head, false, GunCombat.HelmetImpact.RICOCHET)==3
                && GunCombat.damage(10, 30, 50, head, true, none)==15, "Steel protection and boss headshot multipliers");
        test.succeed();
    }
}
