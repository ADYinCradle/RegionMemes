package dev.beatjap.capture;

import dev.beatjap.soldier.FactionSoldier;
import dev.beatjap.soldier.SoldierFaction;
import dev.beatjap.soldier.SoldierTier;
import java.util.List;
import java.util.Optional;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.tags.TagKey;
import net.minecraft.util.Mth;
import net.minecraft.util.random.WeightedRandom;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.enchantment.Enchantment;
import net.minecraft.world.item.enchantment.EnchantmentHelper;
import net.minecraft.world.item.enchantment.Enchantments;
import net.minecraft.world.level.gamerules.GameRules;
import net.neoforged.bus.api.EventPriority;
import net.neoforged.fml.ModContainer;
import net.neoforged.fml.config.ModConfig;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.living.LivingDropsEvent;

public final class JapaneseCapture {
    private static final Identifier AMMO_SAVER = Identifier.parse("beatjapgun:ammo_saver");
    private static final TagKey<Enchantment> CAPTURE = TagKey.create(Registries.ENCHANTMENT,
            Identifier.parse("beatjapgun:on_capture"));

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
            // Vanilla moves dropped equipment out of its slot before LivingDropsEvent.
            if (random.nextDouble() < chance && event.getDrops().stream().noneMatch(drop -> inPool(drop.getItem(), guns))) {
                double enchantChance = officer ? CaptureConfig.OFFICER_ENCHANT_CHANCE.get()
                        : tier == SoldierTier.SQUAD ? CaptureConfig.SQUAD_ENCHANT_CHANCE.get() : 0.0;
                captureGun(soldier, guns, enchantChance).ifPresent(stack -> {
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

    private static boolean inPool(ItemStack stack, List<? extends String> guns) {
        return guns.contains(BuiltInRegistries.ITEM.getKey(stack.getItem()).toString());
    }

    private static Optional<ItemStack> captureGun(FactionSoldier soldier, List<? extends String> guns, double enchantChance) {
        for (var hand : InteractionHand.values()) {
            var held = soldier.getItemInHand(hand);
            if (!held.isEnchanted() || !inPool(held, guns)) continue;

            var gun = new ItemStack(held.getItem());
            for (var entry : held.getTagEnchantments().entrySet()) {
                var enchantment = entry.getKey();
                int level = entry.getIntValue();
                if (!enchantment.is(AMMO_SAVER) && level <= Math.min(2, enchantment.value().getMaxLevel())
                        && gun.supportsEnchantment(enchantment)
                        && EnchantmentHelper.isEnchantmentCompatible(gun.getTagEnchantments().keySet(), enchantment))
                    gun.enchant(enchantment, level);
            }
            if (gun.isEnchanted()) return Optional.of(gun);
        }

        var random = soldier.getRandom();
        String id = guns.get(random.nextInt(guns.size()));
        return BuiltInRegistries.ITEM.getOptional(Identifier.parse(id)).map(item -> {
            var gun = new ItemStack(item);
            if (random.nextDouble() < enchantChance) {
                var registry = soldier.registryAccess().lookupOrThrow(Registries.ENCHANTMENT);
                var allowed = registry.get(CAPTURE).stream().flatMap(tag -> tag.stream())
                        .filter(gun::supportsEnchantment).toList();
                WeightedRandom.getRandomItem(random, allowed, enchantment -> enchantment.value().getWeight())
                        .ifPresent(enchantment -> gun.enchant(enchantment, Mth.nextInt(random, 1,
                                Math.min(2, enchantment.value().getMaxLevel()))));
            }
            return gun;
        });
    }

    private static void addDrop(LivingDropsEvent event, ServerLevel level, FactionSoldier soldier, ItemStack stack) {
        if (stack.isEmpty()) return;
        var drop = new ItemEntity(level, soldier.getX(), soldier.getY(), soldier.getZ(), stack);
        drop.setDefaultPickUpDelay();
        event.getDrops().add(drop);
    }
}
