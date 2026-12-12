package dev.beatjapgun.compat;

import dev.beatjapgun.BeatjapGun;
import dev.beatjapgun.armory.GunCombat;
import dev.beatjapgun.armory.HistoricGun;
import java.util.List;
import net.minecraft.ChatFormatting;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.world.entity.player.Player;
import net.neoforged.bus.api.EventPriority;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.capabilities.EntityCapability;
import net.neoforged.neoforge.event.entity.living.LivingDamageEvent;

@EventBusSubscriber(modid = BeatjapGun.MOD_ID)
public final class SkillLink {
    private static final EntityCapability<Double, String> MODIFIER =
            EntityCapability.create(Identifier.parse("beatjap:skill_modifier"), Double.class, String.class);

    private SkillLink() {}

    private static double multiplier(Player player, String key) {
        var value = player.getCapability(MODIFIER, key);
        return value == null ? 1 : value;
    }

    public static double gunDamageMultiplier(Player player) { return multiplier(player, "gun_damage"); }
    public static double reloadTimeMultiplier(Player player) { return multiplier(player, "reload_time"); }
    public static double recoilMultiplier(Player player) { return multiplier(player, "recoil"); }
    public static double spreadMultiplier(Player player) { return multiplier(player, "spread"); }
    public static double suppressionDurationMultiplier(Player player) { return multiplier(player, "suppression_duration"); }

    public static float flatMeleeBonus(Player player) {
        var value = player.getCapability(MODIFIER, "flat_melee");
        return value == null ? 0 : value.floatValue();
    }

    // After armor and lining, before the victim's LOWEST resistance listener.
    @SubscribeEvent(priority = EventPriority.LOW)
    public static void shot(LivingDamageEvent.Pre event) {
        if (event.getSource() instanceof GunCombat.Gunshot shot && shot.getWeaponItem().getItem() instanceof HistoricGun) {
            event.setNewDamage((float) (event.getNewDamage() * gunDamageMultiplier((Player) shot.getEntity())));
        }
    }

    public static void tooltip(Player player, List<Component> text) {
        double damage = gunDamageMultiplier(player);
        if (damage > 1) text.add(Component.translatable("armory.beatjapgun.skill_damage",
                Math.round((damage - 1) * 100)).withStyle(ChatFormatting.GREEN));
        double recoil = recoilMultiplier(player);
        if (recoil < 1) text.add(Component.translatable("armory.beatjapgun.skill_steadiness",
                Math.round((1 - recoil) * 100), Math.round((1 - spreadMultiplier(player)) * 100)).withStyle(ChatFormatting.GREEN));
    }
}
