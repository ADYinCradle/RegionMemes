package dev.beatjapgun.emplaced.suppression;

import dev.beatjapgun.BeatjapGun;
import dev.beatjapgun.emplaced.EmplacementCrew;
import java.util.function.BooleanSupplier;
import java.util.function.Consumer;
import net.minecraft.resources.Identifier;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.phys.Vec3;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.capabilities.EntityCapability;
import org.jspecify.annotations.Nullable;

@EventBusSubscriber(modid = BeatjapGun.MOD_ID)
public final class SoldierResponse {
    private static final EntityCapability<Consumer, BooleanSupplier> RESPONSE =
            EntityCapability.create(Identifier.parse("beatjap:soldier_suppression"), Consumer.class, BooleanSupplier.class);

    private SoldierResponse() {}

    @SubscribeEvent
    public static void react(SuppressionEvent event) {
        if (!event.heavy && !event.nauseaApplied || !(event.getEntity() instanceof Mob mob)) return;
        @SuppressWarnings("unchecked")
        Consumer<@Nullable Vec3> response = mob.getCapability(RESPONSE, () -> {
            var crew = EmplacementCrew.of(mob);
            return crew != null && crew.onDuty();
        });
        if (response != null) response.accept(event.heavy ? event.source : null);
    }
}
