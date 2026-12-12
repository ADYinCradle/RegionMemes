package dev.beatjapgun.armor;

import com.mojang.serialization.Codec;
import dev.beatjapgun.industry.GunTierConfig;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.ProblemReporter;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.component.ItemAttributeModifiers;
import net.minecraft.world.level.gamerules.GameRules;
import net.minecraft.world.level.storage.TagValueOutput;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.EntityJoinLevelEvent;
import net.neoforged.neoforge.event.entity.living.LivingDropsEvent;

final class SoldierPlates {
    private static final ResourceKey<EntityType<?>> SOLDIER = ResourceKey.create(Registries.ENTITY_TYPE,
            Identifier.fromNamespaceAndPath("beatjap", "japanese_soldier"));
    private static final String BROKEN = "beatjapgun:broken_plates";
    private static final Codec<List<PlateTier>> TIERS = PlateTier.CODEC.listOf(0, 2);

    static void register() {
        NeoForge.EVENT_BUS.addListener(SoldierPlates::equip);
        NeoForge.EVENT_BUS.addListener(SoldierPlates::onDrops);
    }

    private static void equip(EntityJoinLevelEvent event) {
        if (event.loadedFromDisk() || !(event.getLevel() instanceof ServerLevel level)
                || !(event.getEntity() instanceof Mob mob) || !mob.typeHolder().is(SOLDIER)
                || !mob.getItemBySlot(EquipmentSlot.CHEST).isEmpty()) return;

        // finalizeSpawn resolves old unit aliases before the entity joins the level.
        var output = TagValueOutput.createWithContext(ProblemReporter.DISCARDING, level.registryAccess());
        mob.saveWithoutId(output);
        String unit = output.buildResult().getStringOr("unit", "");
        if (!unit.equals("beatjap:ri_company") && !unit.equals("beatjap:ri_division")) return;
        var random = mob.getRandom();
        if (random.nextDouble() >= GunTierConfig.officerChance()) return;

        var chest = new ItemStack(Items.IRON_CHESTPLATE);
        chest.set(DataComponents.ATTRIBUTE_MODIFIERS, ItemAttributeModifiers.EMPTY);
        var plates = new ArrayList<ArmorPlates.Plate>();
        int count = 1 + random.nextInt(2);
        for (int i = 0; i < count; i++) {
            var tier = random.nextBoolean() ? PlateTier.IRON : PlateTier.STEEL;
            plates.add(new ArmorPlates.Plate(tier, GunTierConfig.capacity(tier)));
        }
        ArmorPlates.set(chest, plates);
        mob.setItemSlot(EquipmentSlot.CHEST, chest);
        mob.setDropChance(EquipmentSlot.CHEST, 0);
        mob.getPersistentData().store(BROKEN, TIERS, List.of());
    }

    static boolean keepBroken(LivingEntity mob, PlateTier tier) {
        if (!mob.typeHolder().is(SOLDIER)) return false;
        var data = mob.getPersistentData();
        var saved = data.read(BROKEN, TIERS);
        if (saved.isEmpty()) return false;
        var broken = new ArrayList<>(saved.get());
        broken.add(tier);
        data.store(BROKEN, TIERS, broken);
        return true;
    }

    private static void onDrops(LivingDropsEvent event) {
        var mob = event.getEntity();
        if (!mob.typeHolder().is(SOLDIER) || !(mob.level() instanceof ServerLevel level)
                || !level.getGameRules().get(GameRules.MOB_DROPS)) return;
        var broken = mob.getPersistentData().read(BROKEN, TIERS);
        if (broken.isEmpty()) return;
        for (var plate : ArmorPlates.of(mob.getItemBySlot(EquipmentSlot.CHEST)))
            if (mob.getRandom().nextDouble() < GunTierConfig.dropChance(false)) drop(event, plate.asItem());
        for (var tier : broken.get())
            if (mob.getRandom().nextDouble() < GunTierConfig.dropChance(true)) drop(event, new ItemStack(tier.broken()));
    }

    private static void drop(LivingDropsEvent event, ItemStack stack) {
        var mob = event.getEntity();
        var item = new ItemEntity(mob.level(), mob.getX(), mob.getY(), mob.getZ(), stack);
        item.setDefaultPickUpDelay();
        event.getDrops().add(item);
    }
}
