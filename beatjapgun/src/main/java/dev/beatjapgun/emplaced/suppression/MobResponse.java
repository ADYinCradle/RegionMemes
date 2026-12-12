package dev.beatjapgun.emplaced.suppression;

import net.minecraft.resources.Identifier;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.PathfinderMob;
import net.minecraft.world.entity.ai.navigation.GroundPathNavigation;
import net.minecraft.world.entity.ai.util.DefaultRandomPos;
import net.minecraft.world.entity.ai.util.LandRandomPos;
import net.minecraft.world.entity.animal.AgeableWaterCreature;
import net.minecraft.world.entity.animal.Animal;
import net.minecraft.world.entity.animal.fish.WaterAnimal;
import net.minecraft.world.entity.monster.Enemy;
import net.minecraft.world.entity.npc.villager.Villager;
import net.minecraft.world.level.pathfinder.Path;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.event.entity.living.LivingDeathEvent;
import org.jspecify.annotations.Nullable;

public final class MobResponse {
    public interface Host {
        @Nullable MobResponse beatjapgun$response();
        void beatjapgun$setResponse(@Nullable MobResponse response);
    }

    private final boolean flee;
    private boolean heavy;
    private long until;
    private Vec3 source;
    private long nextPath;
    private @Nullable Path escape;

    private MobResponse(boolean flee) {
        this.flee = flee;
    }

    static void react(SuppressionEvent event) {
        if (!event.heavy && !event.nauseaApplied) return;
        if (!(event.getEntity() instanceof Mob mob) || mob.isNoAi()
                || !EntityType.getKey(mob.getType()).getNamespace().equals(Identifier.DEFAULT_NAMESPACE)) return;
        boolean flee = !(mob instanceof Enemy);
        if (flee && !(mob instanceof Villager || mob instanceof Animal
                || mob instanceof WaterAnimal || mob instanceof AgeableWaterCreature)) return;
        var host = (Host) mob;
        var response = host.beatjapgun$response();
        long now = mob.level().getGameTime();
        if (response == null) {
            response = new MobResponse(flee);
            host.beatjapgun$setResponse(response);
        } else if (!event.heavy && response.heavy && now < response.until) return;
        response.heavy = event.heavy;
        response.until = now + (event.heavy ? 40 : 20);
        response.source = event.source;
    }

    static void death(LivingDeathEvent event) {
        clear(event.getEntity());
    }

    static void clear(LivingEntity entity) {
        if (!(entity instanceof Host host)) return;
        var response = host.beatjapgun$response();
        if (response == null) return;
        if (response.escape != null) {
            var navigation = ((Mob) entity).getNavigation();
            if (navigation.getPath() == response.escape) navigation.stop();
        }
        host.beatjapgun$setResponse(null);
    }

    public boolean pausesActions() { return flee || heavy; }
    public boolean stopsMovement() { return !flee; }

    public void step(Mob mob) {
        long now = mob.level().getGameTime();
        // Resolution runs after the level tick. The last affected AI tick is inclusive.
        if (now > until) clear(mob);
        else if (flee && now >= nextPath) flee((PathfinderMob) mob, now);
    }

    private void flee(PathfinderMob mob, long now) {
        var navigation = mob.getNavigation();
        nextPath = now + 10;
        if (escape != null && navigation.getPath() == escape && !escape.isDone()
                && escape.getTarget().distToCenterSqr(source) > mob.distanceToSqr(source)) return;
        navigation.stop();
        Vec3 destination;
        if (navigation instanceof GroundPathNavigation) {
            destination = LandRandomPos.getPosAway(mob, 3, 9, 0, source);
            if (destination == null) destination = LandRandomPos.getPosAway(mob, 9, 3, source);
        } else destination = DefaultRandomPos.getPosAway(mob, 9, 4, source);
        if (destination != null && destination.distanceToSqr(source) > mob.distanceToSqr(source)) {
            navigation.moveTo(destination.x, destination.y, destination.z, 1.25);
        }
        escape = navigation.getPath();
    }
}
