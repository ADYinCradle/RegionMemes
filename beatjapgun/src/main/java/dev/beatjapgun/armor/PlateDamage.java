package dev.beatjapgun.armor;

import dev.beatjapgun.industry.GunTierConfig;
import java.util.ArrayList;
import java.util.Map;
import java.util.WeakHashMap;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.tags.DamageTypeTags;
import net.minecraft.util.Prediction;
import net.minecraft.world.damagesource.DamageTypes;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.neoforged.neoforge.common.damagesource.DamageContainer;
import net.neoforged.neoforge.event.entity.living.LivingIncomingDamageEvent;

public final class PlateDamage {
    // Cancelled hits never enter actuallyHurt. Their containers can be collected immediately.
    private static final Map<DamageContainer, Float> SHARES = new WeakHashMap<>();

    private PlateDamage() {}

    public static void shot(LivingIncomingDamageEvent event, int piercing) {
        var plates = ArmorPlates.of(event.getEntity().getItemBySlot(EquipmentSlot.CHEST));
        if (!plates.isEmpty())
            SHARES.put(event.getContainer(), GunTierConfig.shotShare(plates.getLast().tier(), piercing));
    }

    public static void other(LivingIncomingDamageEvent event) {
        if (!event.getEntity().getItemBySlot(EquipmentSlot.CHEST).has(ArmorPlates.PLATES.get())) return;
        var source = event.getSource();
        float share;
        if (source.is(DamageTypes.ARROW)) share = GunTierConfig.arrowShare();
        else if (source.is(DamageTypeTags.IS_EXPLOSION)) share = GunTierConfig.explosionShare();
        else if (source.is(DamageTypeTags.IS_PLAYER_ATTACK) || source.is(DamageTypes.MOB_ATTACK)
                || source.is(DamageTypes.MOB_ATTACK_NO_AGGRO) || source.is(DamageTypes.STING)) share = GunTierConfig.meleeShare();
        else return;
        SHARES.put(event.getContainer(), share);
    }

    public static void absorb(ServerLevel level, LivingEntity target, DamageContainer hit) {
        var share = SHARES.remove(hit);
        if (share == null || share == 0 || hit.getNewDamage() <= 0) return;

        var chest = target.getItemBySlot(EquipmentSlot.CHEST);
        if (ArmorPlates.slots(chest) == 0) return;
        var plates = new ArrayList<>(ArmorPlates.of(chest));
        float amount = hit.getNewDamage();
        float pending = amount * share;
        float through = amount - pending;
        boolean broken = false;
        while (pending > 0 && !plates.isEmpty()) {
            var plate = plates.removeLast();
            float remaining = Math.min(plate.remaining(), GunTierConfig.capacity(plate.tier()));
            if (remaining > pending) {
                plates.add(new ArmorPlates.Plate(plate.tier(), remaining - pending));
                pending = 0;
            } else {
                pending -= remaining;
                broken = true;
                var scrap = plate.tier().broken();
                if (target instanceof Player player)
                    player.getInventory().placeItemBackInInventory(scrap.getDefaultInstance(), Prediction.SERVER_ONLY);
                else if (!SoldierPlates.keepBroken(target, plate.tier())) target.spawnAtLocation(level, scrap);
            }
        }
        ArmorPlates.set(chest, plates);
        hit.setNewDamage(through + pending);
        if (broken) level.playSound(null, target.blockPosition(), SoundEvents.ITEM_BREAK.value(), target.getSoundSource(), .8F, 1F);
    }
}
