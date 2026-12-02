package dev.beatjap.capture;

import dev.beatjap.soldier.FactionSoldier;
import dev.beatjap.soldier.SoldierFaction;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.enchantment.EnchantmentHelper;
import net.minecraft.world.item.enchantment.Enchantments;
import net.minecraft.world.level.gamerules.GameRules;
import net.neoforged.bus.api.EventPriority;
import net.neoforged.fml.ModContainer;
import net.neoforged.fml.config.ModConfig;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.living.LivingDropsEvent;

public final class JapaneseCapture {
    private JapaneseCapture() {}

    public static void register(ModContainer container) {
        container.registerConfig(ModConfig.Type.SYNCED, CaptureConfig.SPEC, "beatjap-capture-server.toml");
        NeoForge.EVENT_BUS.addListener(EventPriority.LOWEST, JapaneseCapture::addDrops);
    }

    private static void addDrops(LivingDropsEvent event) {
        if (event.isCanceled() || !(event.getEntity() instanceof FactionSoldier soldier)
                || soldier.getFaction() != SoldierFaction.RI || !(soldier.level() instanceof ServerLevel level)
                || !CaptureConfig.SPEC.isLoaded() || !CaptureConfig.ENABLED.get()
                || !level.getGameRules().get(GameRules.MOB_DROPS)) return;

        var attacker = event.getSource().getEntity();
        if (CaptureConfig.PLAYER_KILLS_ONLY.get() && !event.isRecentlyHit() && !(attacker instanceof Player)) return;

        var tier = soldier.getTier();
        boolean officer = tier != null && CaptureConfig.OFFICER_TIERS.get().contains(tier.getSerializedName());
        var guns = officer ? CaptureConfig.OFFICER_GUNS.get() : CaptureConfig.NORMAL_GUNS.get();
        double chance = officer ? CaptureConfig.OFFICER_CHANCE.get() : CaptureConfig.NORMAL_CHANCE.get();
        var random = soldier.getRandom();
        if (!guns.isEmpty()) {
            if (attacker instanceof LivingEntity living) {
                var looting = level.registryAccess().lookupOrThrow(Registries.ENCHANTMENT).get(Enchantments.LOOTING);
                chance += looting.map(enchantment -> EnchantmentHelper.getEnchantmentLevel(enchantment, living))
                        .orElse(0) * CaptureConfig.LOOTING_BONUS.get();
            }
            if (random.nextDouble() < chance) {
                String id = guns.get(random.nextInt(guns.size()));
                BuiltInRegistries.ITEM.getOptional(Identifier.parse(id)).ifPresent(item -> {
                    var stack = new ItemStack(item);
                    if (stack.isDamageableItem()) {
                        int maxDamage = stack.getMaxDamage();
                        int min = Math.max(1, Mth.ceil(maxDamage * CaptureConfig.MIN_DURABILITY.get()));
                        int max = Math.max(min, Mth.floor(maxDamage * CaptureConfig.MAX_DURABILITY.get()));
                        stack.setDamageValue(maxDamage - Mth.nextInt(random, min, max));
                    }
                    addDrop(event, level, soldier, stack);
                });
            }
        }

        if (random.nextDouble() < CaptureConfig.AMMO_CHANCE.get()) {
            BuiltInRegistries.ITEM.getOptional(Identifier.parse(CaptureConfig.AMMO_ITEM.get())).ifPresent(item -> {
                var stack = new ItemStack(item);
                int min = CaptureConfig.MIN_AMMO.get();
                int max = Math.max(min, CaptureConfig.MAX_AMMO.get());
                stack.setCount(Math.min(stack.getMaxStackSize(), Mth.nextInt(random, min, max)));
                addDrop(event, level, soldier, stack);
            });
        }
    }

    private static void addDrop(LivingDropsEvent event, ServerLevel level, FactionSoldier soldier, ItemStack stack) {
        if (stack.isEmpty()) return;
        var drop = new ItemEntity(level, soldier.getX(), soldier.getY(), soldier.getZ(), stack);
        drop.setDefaultPickUpDelay();
        event.getDrops().add(drop);
    }
}
