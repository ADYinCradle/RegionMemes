package dev.beatjapgun.armory;

import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.tags.TagKey;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.level.gamerules.GameRules;
import net.minecraft.world.level.storage.loot.LootTable;
import net.neoforged.bus.api.EventPriority;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.living.LivingDropsEvent;

final class JapaneseCapture {
    private static final TagKey<EntityType<?>> SOLDIERS = TagKey.create(Registries.ENTITY_TYPE, Armory.id("drops_japanese_guns"));
    private static final ResourceKey<LootTable> LOOT = ResourceKey.create(Registries.LOOT_TABLE, Armory.id("entities/japanese_capture"));

    private JapaneseCapture() {}

    static void register() {
        NeoForge.EVENT_BUS.addListener(EventPriority.LOWEST, JapaneseCapture::addDrops);
    }

    private static void addDrops(LivingDropsEvent event) {
        var soldier = event.getEntity();
        if (event.isCanceled() || !(soldier.level() instanceof ServerLevel level)
                || !soldier.getType().builtInRegistryHolder().is(SOLDIERS)
                || !level.getGameRules().get(GameRules.MOB_DROPS)) return;
        soldier.dropFromLootTable(level, event.getSource(), event.isRecentlyHit(), LOOT, stack -> {
            var drop = new ItemEntity(level, soldier.getX(), soldier.getY(), soldier.getZ(), stack);
            drop.setDefaultPickUpDelay();
            event.getDrops().add(drop);
        });
    }
}
