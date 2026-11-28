package dev.beatjapgun.checks;

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.mojang.serialization.JsonOps;
import dev.beatjapgun.armory.*;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.commands.arguments.EntityAnchorArgument;
import net.minecraft.core.BlockPos;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.nbt.NbtOps;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EntityTypes;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.ContainerLevelAccess;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.crafting.CraftingInput;
import net.minecraft.world.item.crafting.RecipeType;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Blocks;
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

    static void catalog(GameTestHelper test) {
        var level = test.getLevel();
        Item i=Items.IRON_INGOT, c=Items.COPPER_INGOT, w=Items.OAK_PLANKS, p=Items.PAPER, a=Items.AIR;
        var blanks = List.of(craft(level,c,p,a,i,c),craft(level,w,i,w,a,p,c),
                craft(level,i,w,i,a,p,a,a,w),craft(level,a,c,p,i,Items.GOLD_INGOT,i,a,c));
        test.assertTrue(craft(level,i,c,i,w,Items.CRAFTING_TABLE,w,w,a,w).is(Armory.WORKSHOP_ITEM.get()), "Workshop recipe");
        var rounds = craft(level,Items.IRON_NUGGET,Items.REDSTONE);
        test.assertTrue(rounds.is(Armory.AMMO.get()) && rounds.getCount()==12, "Round recipe");
        var player = test.makeMockPlayer(GameType.SURVIVAL);
        var menu = open(test,player);
        for (var body : WeaponBody.values()) {
            var blank = blanks.get(body.ordinal());
            test.assertTrue(blank.is(Armory.blank(body)), "Unique blank recipe for " + body);
            int button = WorkshopMenu.FORGE+body.ordinal();
            test.assertTrue(!menu.clickMenuButton(player,button), "Made a gun without a blank");
            player.getInventory().add(blank);
            test.assertTrue(menu.clickMenuButton(player,button) && menu.gunStack().is(Armory.gun(body)),
                    "Same player must be able to make either faction and any era on this tick: " + body);
            test.assertTrue(GunLoadout.of(menu.gunStack()).equals(GunLoadout.EMPTY) &&
                    player.getInventory().countItem(Armory.blank(body)) == 0, "New body or consumed blank");
            menu.getSlot(0).remove(1);
        }
        player.getInventory().add(new ItemStack(Armory.blank(WeaponBody.C96)));
        player.setPos(test.absoluteVec(new Vec3(100,2,0)));
        test.assertTrue(!menu.clickMenuButton(player,WorkshopMenu.FORGE) && menu.gunStack().isEmpty(),"Remote workshop access");
        test.succeed();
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

        var oldItems = new ArrayList<Item>(List.of(Armory.AMMO.get(), Armory.WORKSHOP_ITEM.get()));
        for (var body : WeaponBody.values()) {
            oldItems.add(Armory.gun(body));
            oldItems.add(Armory.blank(body));
        }
        for (var part : WorkshopModule.values()) oldItems.add(Armory.module(part));
        for (var item : oldItems) {
            var canonical = BuiltInRegistries.ITEM.getKey(item);
            var stored = new JsonObject();
            stored.addProperty("id", "beatjap:" + canonical.getPath());
            var decoded = ItemStack.CODEC.parse(saveOps, stored).getOrThrow();
            test.assertTrue(decoded.is(item) && canonical.getNamespace().equals("beatjapgun"), "Moved item " + canonical);
        }

        var loaded = ItemStack.CODEC.parse(saveOps, JsonParser.parseString("""
                {"id":"beatjap:type_100","count":1,"components":{
                "beatjap:loadout":{"rounds":21,"modules":["scope","extended_magazine"]},
                "minecraft:damage":9,"minecraft:custom_model_data":{"flags":[true,true]}}}
                """)).getOrThrow();
        var state = GunLoadout.of(loaded);
        test.assertTrue(loaded.is(Armory.gun(WeaponBody.TYPE_100)) && state.rounds()==21 &&
                state.capacity(WeaponBody.TYPE_100)==24 && loaded.getDamageValue()==9 &&
                state.installed(WorkshopModule.Socket.OPTIC)==WorkshopModule.SCOPE &&
                loaded.get(DataComponents.CUSTOM_MODEL_DATA).flags().equals(List.of(true,true)), "Loaded 0.3.0 equipment");
        var resaved = ItemStack.CODEC.encodeStart(saveOps,loaded).getOrThrow().getAsJsonObject();
        test.assertTrue(resaved.get("id").getAsString().equals("beatjapgun:type_100") &&
                resaved.getAsJsonObject("components").has("beatjapgun:loadout"), "Canonical IDs on next save");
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
        var gun = new ItemStack(Armory.gun(WeaponBody.TYPE_100));
        menu.getSlot(0).set(gun);
        for (var module : WorkshopModule.values()) player.getInventory().add(new ItemStack(Armory.module(module)));
        for (var module : List.of(WorkshopModule.EXTENDED_MAGAZINE,WorkshopModule.EMBER_RUNE,WorkshopModule.SCOPE,WorkshopModule.ECHO_SEAL)) {
            test.assertTrue(menu.clickMenuButton(player,WorkshopMenu.INSTALL+module.ordinal()) &&
                    player.getInventory().countItem(Armory.module(module)) == 0, "Install " + module);
        }
        test.assertTrue(!menu.clickMenuButton(player,WorkshopMenu.INSTALL+WorkshopModule.VENOM_RUNE.ordinal()) &&
                player.getInventory().countItem(Armory.module(WorkshopModule.VENOM_RUNE)) == 1, "Conflicting ammunition modules");
        test.assertTrue(GunLoadout.of(gun).capacity(WeaponBody.TYPE_100)==24,"Extended capacity");
        GunLoadout.of(gun).setRounds(gun,23);
        test.assertTrue(menu.clickMenuButton(player,WorkshopMenu.SOCKET) && !menu.clickMenuButton(player,WorkshopMenu.SOCKET),
                "One removal per fitted module");
        test.assertTrue(player.getInventory().countItem(Armory.module(WorkshopModule.EXTENDED_MAGAZINE))==1 &&
                GunLoadout.of(gun).rounds()==16 && player.getInventory().countItem(Armory.AMMO.get())==7,
                "Excess rounds returned exactly once");
        var ops = test.getLevel().registryAccess().createSerializationContext(NbtOps.INSTANCE);
        var restored=ItemStack.CODEC.parse(ops,ItemStack.CODEC.encodeStart(ops,gun).getOrThrow()).getOrThrow();
        test.assertTrue(ItemStack.isSameItemSameComponents(gun,restored), "Fittings and rounds survive save/load");
        var serviceGun = new ItemStack(Armory.gun(WeaponBody.TYPE_38));
        menu.getSlot(0).set(serviceGun);
        test.assertTrue(!menu.clickMenuButton(player,WorkshopMenu.INSTALL) &&
                !menu.clickMenuButton(player,WorkshopMenu.SOCKET+1), "One-slot body restricted");
        menu.removed(player);
        test.assertTrue(player.getInventory().countItem(Armory.gun(WeaponBody.TYPE_38))==1 && menu.gunStack().isEmpty(),
                "Return workpiece on closing");
        test.getLevel().getServer().getPlayerList().remove(player);
        test.succeed();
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
        gun.set(Armory.LOADOUT.get(),new GunLoadout(0,List.of(WorkshopModule.VENOM_RUNE,WorkshopModule.ECHO_SEAL)));
        player.setItemInHand(HAND,gun);
        player.getInventory().add(new ItemStack(Armory.AMMO.get(),6));
        test.assertTrue(!gun.use(level,player,HAND).consumesAction(), "Empty gun fired");
        test.assertTrue(HistoricGun.startReload(player,HAND) && !HistoricGun.startReload(player,HAND), "Reload must start once");
        player.setItemInHand(HAND,ItemStack.EMPTY);
        var target = test.spawnWithNoFreeWill(EntityTypes.COW,new BlockPos(0,2,4));
        target.setNoGravity(true);
        target.getAttribute(Attributes.KNOCKBACK_RESISTANCE).setBaseValue(1);
        float health = target.getHealth();
        test.runAfterDelay(3,() -> {
            test.assertTrue(player.getInventory().countItem(Armory.AMMO.get())==6 && GunLoadout.of(gun).rounds()==0,
                    "Cancelled reload consumed stock");
            player.setItemInHand(HAND,gun);
            test.assertTrue(HistoricGun.startReload(player,HAND), "Restart reload");
        });
        test.runAfterDelay(39,() -> {
            test.assertTrue(GunLoadout.of(gun).rounds()==6 && player.getInventory().countItem(Armory.AMMO.get())==0,
                    "Partial reload with six rounds");
            test.setBlock(new BlockPos(0,2,2),Blocks.STONE);
            test.setBlock(new BlockPos(0,3,2),Blocks.STONE);
            player.lookAt(EntityAnchorArgument.Anchor.EYES,target.getBoundingBox().getCenter());
            test.assertTrue(player.gameMode.useItem(player,level,gun,HAND).consumesAction(), "Normal game-mode use");
            player.stopUsingItem();
            test.assertTrue(target.getHealth()==health && GunLoadout.of(gun).rounds()==5,"Cover blocks shots");
            test.setBlock(new BlockPos(0,2,2),Blocks.AIR);
            test.setBlock(new BlockPos(0,3,2),Blocks.AIR);
        });
        test.runAfterDelay(45,() -> {
            player.lookAt(EntityAnchorArgument.Anchor.EYES,target.getBoundingBox().getCenter());
            test.assertTrue(player.gameMode.useItem(player,level,gun,HAND).consumesAction(),"Begin held fire");
            test.assertTrue(target.hasEffect(MobEffects.POISON) && target.hasEffect(MobEffects.GLOWING),
                    "Game status effects from installed modules");
        });
        test.runAfterDelay(50, () -> test.assertTrue(target.getHealth() <= health - 2 * WeaponBody.TYPE_100.damage,
                "Two consecutive hits must each apply body damage"));
        test.runAfterDelay(65,() -> {
            test.assertTrue(GunLoadout.of(gun).rounds()==0 && gun.getDamageValue()==6 && !player.isUsingItem(),
                    "Holding once must empty the magazine and stop");
            var emberGun = new ItemStack(Armory.gun(WeaponBody.C96));
            emberGun.set(Armory.LOADOUT.get(),new GunLoadout(1,List.of(WorkshopModule.EMBER_RUNE)));
            player.setItemInHand(HAND,emberGun);
            var second=test.spawnWithNoFreeWill(EntityTypes.PIG,new BlockPos(2,2,0));
            player.lookAt(EntityAnchorArgument.Anchor.EYES,second.getBoundingBox().getCenter());
            player.gameMode.useItem(player,level,emberGun,HAND);
            test.assertTrue(second.isOnFire(),"Ember hit did not apply the game fire effect");
            level.getServer().getPlayerList().remove(player);
            test.succeed();
        });
    }
}
