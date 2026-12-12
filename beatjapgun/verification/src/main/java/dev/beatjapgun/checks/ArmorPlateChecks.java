package dev.beatjapgun.checks;

import com.mojang.serialization.JsonOps;
import dev.beatjapgun.armor.ArmorPlates;
import dev.beatjapgun.armor.ArmorPlates.Plate;
import dev.beatjapgun.armor.PlateTier;
import dev.beatjapgun.armory.Armory;
import dev.beatjapgun.armory.GunCombat;
import dev.beatjapgun.armory.WeaponBody;
import dev.beatjapgun.industry.GunTierEffects;
import dev.beatjapgun.industry.MaterialTier;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.ProblemReporter;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.damagesource.DamageTypes;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.AnvilMenu;
import net.minecraft.world.inventory.ContainerInput;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.storage.TagValueInput;
import net.minecraft.world.phys.EntityHitResult;
import net.minecraft.world.phys.Vec3;
import net.neoforged.fml.ModList;
import net.neoforged.neoforge.common.CommonHooks;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.EventHooks;
import net.neoforged.neoforge.event.entity.living.LivingDropsEvent;

final class ArmorPlateChecks {
    private static final WeaponBody RIFLE = WeaponBody.ZHONGZHENG_RIFLE;
    private static final InteractionHand HAND = InteractionHand.MAIN_HAND;
    private static final EquipmentSlot CHEST = EquipmentSlot.CHEST;

    static void plates(GameTestHelper test) {
        var level = test.getLevel();
        var target = test.makeMockPlayer(GameType.SURVIVAL);
        target.setPos(test.absoluteVec(new Vec3(.5, 2, .5)));
        target.setNoGravity(true);
        var chest = new ItemStack(Items.NETHERITE_CHESTPLATE);
        chest.set(DataComponents.REPAIR_COST, 7);
        target.setItemSlot(CHEST, chest);
        target.setItemSlot(EquipmentSlot.HEAD, new ItemStack(Items.NETHERITE_HELMET));
        target.setItemSlot(EquipmentSlot.LEGS, new ItemStack(Items.NETHERITE_LEGGINGS));
        target.setItemSlot(EquipmentSlot.FEET, new ItemStack(Items.NETHERITE_BOOTS));
        target.tick();
        float factory = (float) GunTierEffects.bodyDamage(RIFLE, MaterialTier.FACTORY, 0);
        test.assertTrue(factory == 18 && close(shoot(test, target, factory, 0, false), 4.77504),
                "Full netherite reduces a factory shot by 73.472%");

        var insert = new ItemStack(PlateTier.NETHERITE.plate());
        target.setItemInHand(HAND, insert);
        insert.use(level, target, HAND);
        for (int i = 0; i < 23; i++) target.tick();
        test.assertTrue(ArmorPlates.of(chest).isEmpty() && target.isUsingItem(), "No early installation");
        target.tick();
        test.assertTrue(insert.isEmpty() && ArmorPlates.of(chest).getLast().remaining() == 40, "Install after 24 ticks");
        test.assertTrue(close(shoot(test, target, 4, 0, true), 1.6) && ArmorPlates.of(chest).getLast().remaining() == 40,
                "Headshots skip plates and armor cannot absorb more than 80%");
        var arrow = new DamageSource(level.registryAccess().lookupOrThrow(Registries.DAMAGE_TYPE).getOrThrow(DamageTypes.ARROW));
        float health = target.getHealth();
        test.assertTrue(target.hurtServer(level, arrow, 11) && close(health - target.getHealth(), 1.342)
                && !target.hurtServer(level, arrow, 11), "An arrow uses vanilla armor and its cooldown rejects a repeat");

        target.setItemSlot(CHEST, ItemStack.EMPTY);
        target.setItemInHand(HAND, chest);
        target.setShiftKeyDown(true);
        CommonHooks.onItemRightClick(target, HAND);
        var inventory = target.getInventory();
        var removed = inventory.getNonEquipmentItems().stream().filter(s -> s.is(PlateTier.NETHERITE.plate())).findFirst().orElseThrow();
        test.assertFalse(chest.has(ArmorPlates.PLATES.get()), "Removing the last plate clears the component");
        var restored = anvil(test, target, chest, removed);
        test.assertTrue(restored.get(DataComponents.REPAIR_COST) == 7
                && ArmorPlates.of(restored).equals(List.of(new Plate(PlateTier.NETHERITE, 34.5F))),
                "Free reinstallation preserves fractional charge and anvil penalty");

        restored.set(ArmorPlates.PLATES.get(), List.of(new Plate(PlateTier.IRON, 16), new Plate(PlateTier.STEEL, 2.5F),
                new Plate(PlateTier.NETHERITE, 1.5F)));
        var ops = level.registryAccess().createSerializationContext(JsonOps.INSTANCE);
        var saved = ItemStack.CODEC.encodeStart(ops, restored).getOrThrow();
        chest = ItemStack.CODEC.parse(ops, saved).getOrThrow();
        target.setItemInHand(HAND, ItemStack.EMPTY);
        target.setItemSlot(CHEST, chest);
        target.setHealth(20);
        float conditional = (float) GunTierEffects.bodyDamage(RIFLE, MaterialTier.STAR, .18);
        float loss = shoot(test, target, conditional, 3, false);
        var plates = ArmorPlates.of(chest);
        test.assertTrue(close(conditional, 35.4) && close(loss, 4.50716) && plates.size() == 1
                && close(plates.getFirst().remaining(), .884), "Piercing III assigns 54% once across three plates");
        test.assertTrue(close(shoot(test, target, factory, 0, false), 4.40496) && ArmorPlates.of(chest).isEmpty(),
                "Excess reaches armor after the last plate breaks");
        test.assertTrue(inventory.countItem(PlateTier.NETHERITE.broken()) == 1 && inventory.countItem(PlateTier.IRON.broken()) == 1,
                "Broken plates return at the original tiers");
        var scrap = inventory.removeItemNoUpdate(inventory.findSlotMatchingItem(new ItemStack(PlateTier.STEEL.broken())));
        var repaired = anvil(test, target, scrap, Armory.STEEL_INGOT.toStack(2));
        test.assertTrue(ItemStack.matches(repaired, new ItemStack(PlateTier.STEEL.plate())), "One steel ingot restores a full plate");

        if (ModList.get().isLoaded("beatjap")) officers(test);
        test.succeed();
    }

    private static boolean close(float actual, double expected) { return Math.abs(actual - expected) < .0001; }

    private static float shoot(GameTestHelper test, LivingEntity target, float damage, int piercing, boolean head) {
        var hit = new EntityHitResult(target, head ? target.getEyePosition() : target.getBoundingBox().getCenter());
        float health = target.getHealth();
        GunCombat.hit(test.getLevel(), test.makeMockPlayer(GameType.SURVIVAL), RIFLE, hit.getLocation().add(0, 0, 2),
                hit, RIFLE.range, damage, piercing);
        return health - target.getHealth();
    }

    private static ItemStack anvil(GameTestHelper test, Player player, ItemStack left, ItemStack right) {
        var menu = new AnvilMenu(1, player.getInventory());
        int count = right.getCount();
        menu.getSlot(AnvilMenu.INPUT_SLOT).set(left);
        menu.getSlot(AnvilMenu.ADDITIONAL_SLOT).set(right);
        test.assertTrue(menu.getCost() == 0 && menu.getSlot(AnvilMenu.RESULT_SLOT).mayPickup(player), "Zero-level result can be taken");
        menu.clicked(AnvilMenu.RESULT_SLOT, 0, ContainerInput.PICKUP, player);
        test.assertTrue(!menu.getCarried().isEmpty() && menu.getSlot(AnvilMenu.ADDITIONAL_SLOT).getItem().getCount() == count - 1,
                "Taking the result consumes one material");
        return menu.getCarried();
    }

    private static void officers(GameTestHelper test) {
        var infantry = soldier(test, "ri_machine_gunner");
        test.assertTrue(infantry.getItemBySlot(CHEST).isEmpty(), "The old gunner alias resolves to ordinary infantry");
        infantry.discard();
        var officer = soldier(test, "ri_company");
        var chest = officer.getItemBySlot(CHEST);
        test.assertTrue(ArmorPlates.of(chest).size() == 2 && officer.getDropChances().byEquipment(CHEST) == 0,
                "An officer carries two plates without a duplicate equipment drop");
        shoot(test, officer, 26, 0, false);
        test.assertTrue(ArmorPlates.of(chest).size() == 1, "A broken plate leaves its carrier");
        // Intact/broken rolls: .098/.448, then .364/.694.
        var drops = new ArrayList<ItemEntity>();
        officer.getRandom().setSeed(4098);
        NeoForge.EVENT_BUS.post(new LivingDropsEvent(officer, test.getLevel().damageSources().generic(), drops, false));
        test.assertTrue(drops.size() == 2 && drops.getFirst().getItem().is(PlateTier.STEEL.plate())
                && drops.getLast().getItem().is(PlateTier.IRON.broken()), "Remaining and broken plates roll separately");
        drops.clear();
        officer.getRandom().setSeed(12288);
        NeoForge.EVENT_BUS.post(new LivingDropsEvent(officer, test.getLevel().damageSources().generic(), drops, false));
        test.assertTrue(drops.isEmpty(), "A 36% roll misses the intact plate");
        officer.discard();
    }

    private static Mob soldier(GameTestHelper test, String unit) {
        ServerLevel level = test.getLevel();
        var type = BuiltInRegistries.ENTITY_TYPE.getOptional(Identifier.fromNamespaceAndPath("beatjap", "japanese_soldier")).orElseThrow();
        var mob = (Mob) type.create(level, EntitySpawnReason.EVENT);
        var tag = new CompoundTag();
        tag.putString("unit", "beatjap:" + unit);
        mob.load(TagValueInput.create(ProblemReporter.DISCARDING, level.registryAccess(), tag));
        mob.setPos(test.absoluteVec(new Vec3(.5, 2, .5)));
        EventHooks.finalizeMobSpawn(mob, level, level.getCurrentDifficultyAt(mob.blockPosition()), EntitySpawnReason.EVENT, null);
        mob.getRandom().setSeed(4096);
        level.addFreshEntity(mob);
        return mob;
    }
}
