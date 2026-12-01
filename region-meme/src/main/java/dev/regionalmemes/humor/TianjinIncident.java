package dev.regionalmemes.humor;

import java.util.Comparator;
import java.util.HashMap;
import java.util.Map;
import java.util.UUID;
import java.util.WeakHashMap;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Pose;
import net.minecraft.world.entity.npc.villager.Villager;
import net.minecraft.world.item.Items;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.event.entity.living.LivingIncomingDamageEvent;

public final class TianjinIncident {
    private static final Identifier RULE = Humor.id("r08");
    private static final Identifier JAPANESE_SOLDIER = Identifier.parse("beatjap:japanese_soldier");
    private static final int DEMAND = 3;
    private static final int PURSUIT = 45 * 20;
    private static final String LINE = "meme.regional_memes.r08.";
    private static final Map<ServerLevel, Map<UUID, Incident>> INCIDENTS = new WeakHashMap<>();

    private record Incident(UUID actor, Village village, Vec3 fall, long began, boolean japanese) {}

    static void register() {
        Meme.registerSpecial(Humor.id("tianjin_fall"), TianjinIncident::fall);
        Meme.registerSpecial(Humor.id("tianjin_payment"), TianjinIncident::pay);
    }

    private static boolean japanese(LivingEntity actor) {
        return BuiltInRegistries.ENTITY_TYPE.getKey(actor.getType()).equals(JAPANESE_SOLDIER);
    }

    static boolean passingSoldier(LivingEntity actor) {
        return Humor.active(RULE) && actor.getDeltaMovement().horizontalDistanceSqr() > .0025 && japanese(actor);
    }

    private static void fall(Meme.Context context) {
        var villager = context.speaker();
        if (!(context.actor() instanceof LivingEntity actor) || villager == null || villager.isBaby()
                || villager.isSleeping() || villager.isTrading() || villager.isPassenger()) return;
        var level = context.level();
        var incidents = INCIDENTS.computeIfAbsent(level, key -> new HashMap<>());
        if (incidents.containsKey(villager.getUUID())) return;
        var incident = new Incident(actor.getUUID(), context.village(), villager.position(), level.getGameTime(), japanese(actor));
        incidents.put(villager.getUUID(), incident);
        villager.getNavigation().stop();
        villager.setDeltaMovement(Vec3.ZERO);
        villager.setPose(Pose.SLEEPING);
        HumorSpeech.say(level, villager, LINE + (incident.japanese ? "soldier" : "fall"), 80);
    }

    private static void pay(Meme.Context context) {
        var player = context.player();
        var villager = context.speaker();
        var incidents = INCIDENTS.get(context.level());
        if (incidents == null || villager == null || player == null) return;
        var incident = incidents.get(villager.getUUID());
        if (incident == null || !incident.actor.equals(player.getUUID())) return;
        context.trade().denied = true;
        int have = player.getInventory().countItem(Items.EMERALD);
        if (have < DEMAND) {
            HumorSpeech.say(context.level(), villager, LINE + "demand", 80);
            return;
        }
        player.getInventory().clearOrCountMatchingItems(stack -> stack.is(Items.EMERALD), false, DEMAND,
                player.inventoryMenu.getCraftSlots());
        incidents.remove(villager.getUUID());
        stand(villager);
    }

    static void hit(LivingIncomingDamageEvent event) {
        if (!(event.getEntity() instanceof Villager villager) || !(villager.level() instanceof ServerLevel level)
                || !(event.getSource().getEntity() instanceof ServerPlayer player) || player.isCreative()
                || !Humor.active(RULE)) return;
        var incidents = INCIDENTS.get(level);
        var incident = incidents == null ? null : incidents.remove(villager.getUUID());
        if (incident == null) return;
        stand(villager);
        MemeEvents.startFight(level, RULE, villager, player, 400);
        level.getEntitiesOfClass(Villager.class, villager.getBoundingBox().inflate(12), other -> other != villager
                && other.isAlive() && !other.isSleeping() && !other.isBaby() && !other.isTrading()
                && !incidents.containsKey(other.getUUID()) && incident.village.contains(other.blockPosition(), 0))
                .stream().sorted(Comparator.comparingDouble(villager::distanceToSqr)).limit(3)
                .forEach(other -> MemeEvents.startFight(level, RULE, other, player, 400));
    }

    public static boolean controlsAi(Villager villager, ServerLevel level) {
        var incidents = INCIDENTS.get(level);
        return incidents != null && incidents.containsKey(villager.getUUID()) && Humor.active(RULE);
    }

    static void tick(ServerLevel level) {
        var incidents = INCIDENTS.get(level);
        if (incidents == null || incidents.isEmpty()) return;
        long now = level.getGameTime();
        incidents.entrySet().removeIf(entry -> {
            if (!(level.getEntity(entry.getKey()) instanceof Villager villager)) return true;
            var incident = entry.getValue();
            if (!Humor.active(RULE) || !villager.isAlive() || now - incident.began >= PURSUIT
                    || !(level.getEntity(incident.actor) instanceof LivingEntity actor) || !actor.isAlive()
                    || actor.isSpectator() || villager.distanceToSqr(actor) > 32 * 32) {
                stand(villager);
                return true;
            }
            if (villager.getPose() == Pose.SLEEPING) {
                if (now - incident.began < 80 && villager.distanceToSqr(actor) <= 9) {
                    villager.setPos(incident.fall.x, villager.getY(), incident.fall.z);
                    villager.setDeltaMovement(0, villager.getDeltaMovement().y, 0);
                    return false;
                }
                stand(villager);
                HumorSpeech.say(level, villager, LINE + (incident.japanese ? "soldier" : "demand"), 80);
            }
            if ((now + villager.getId()) % 10 == 0) {
                villager.getLookControl().setLookAt(actor, 60, 60);
                if (villager.distanceToSqr(actor) > 4) villager.getNavigation().moveTo(actor, .85);
                else villager.getNavigation().stop();
            }
            if ((now - incident.began) % 100 == 0) {
                HumorSpeech.say(level, villager, LINE + (incident.japanese ? "soldier" : "demand"), 80);
            }
            return false;
        });
    }

    private static void stand(Villager villager) {
        if (villager.getPose() == Pose.SLEEPING && !villager.isSleeping()) villager.setPose(Pose.STANDING);
        villager.getNavigation().stop();
    }

    private TianjinIncident() {}
}
