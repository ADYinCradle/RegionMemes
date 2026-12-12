package dev.beatjapgun.melee;

import dev.beatjapgun.armory.Armory;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.tags.TagKey;
import net.minecraft.util.ProblemReporter;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.gamerules.GameRules;
import net.minecraft.world.level.storage.TagValueOutput;
import net.neoforged.neoforge.event.entity.living.LivingDropsEvent;

final class MeleeDrops {
    private static final ResourceKey<EntityType<?>> SOLDIER = ResourceKey.create(Registries.ENTITY_TYPE,
            Identifier.fromNamespaceAndPath("beatjap", "japanese_soldier"));
    private static final TagKey<EntityType<?>> POLICE = TagKey.create(Registries.ENTITY_TYPE, Armory.id("collaboration_police"));

    static void onDrops(LivingDropsEvent event) {
        var mob = event.getEntity();
        if (!(event.isRecentlyHit() || event.getSource().getEntity() instanceof Player)
                || !(mob.level() instanceof ServerLevel level) || !level.getGameRules().get(GameRules.MOB_DROPS)) return;
        ItemStack stack;
        if (mob.typeHolder().is(SOLDIER)) {
            var output = TagValueOutput.createWithContext(ProblemReporter.DISCARDING, level.registryAccess());
            mob.saveWithoutId(output);
            OfficerSword.Tassel tassel;
            switch (output.buildResult().getStringOr("unit", "")) {
                case "beatjap:ri_company" -> tassel = OfficerSword.Tassel.COMPANY;
                case "beatjap:ri_division" -> tassel = OfficerSword.Tassel.GENERAL;
                default -> { return; }
            }
            if (mob.getRandom().nextDouble() >= MeleeConfig.OFFICER_CHANCE.get()) return;
            stack = MeleeItems.OFFICER_SWORD.toStack();
            stack.set(OfficerSword.TASSEL.get(), tassel);
        } else if (mob.typeHolder().is(POLICE)) {
            if (mob.getRandom().nextDouble() >= MeleeConfig.POLICE_CHANCE.get()) return;
            stack = MeleeItems.POLICE_BATON.toStack();
        } else return;

        var item = new ItemEntity(level, mob.getX(), mob.getY(), mob.getZ(), stack);
        item.setDefaultPickUpDelay();
        event.getDrops().add(item);
    }
}
