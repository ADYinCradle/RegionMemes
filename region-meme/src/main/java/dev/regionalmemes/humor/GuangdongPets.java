package dev.regionalmemes.humor;

import java.util.Comparator;
import java.util.Optional;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.EntityTypes;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.TamableAnimal;
import net.minecraft.world.entity.ai.behavior.EntityTracker;
import net.minecraft.world.entity.ai.memory.MemoryModuleType;
import net.minecraft.world.entity.ai.memory.WalkTarget;
import net.minecraft.world.entity.npc.villager.Villager;
import net.minecraft.world.entity.npc.villager.VillagerProfession;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.trading.ItemCost;
import net.minecraft.world.item.trading.MerchantOffer;

public final class GuangdongPets {
    private static final Identifier RULE = Humor.id("r17");
    private static final Identifier REGION = Humor.id("guangdong");
    private static final Identifier LOSS = Humor.id("system/pet_loss");
    private static final String VISIT = "regional_memes:pet_visit";
    private static final String STOCK = "regional_memes:soup_stock";
    private static final String LINE = "meme.regional_memes.r17.";

    public interface ShoulderAccess {
        void regionalMemes$left(CompoundTag data);
        void regionalMemes$right(CompoundTag data);
    }

    static void register() {
        Meme.registerSpecial(Humor.id("pet_overnight"), GuangdongPets::visit);
        Meme.registerSpecial(Humor.id("butcher_soup"), GuangdongPets::soup);
    }

    private static boolean isPet(LivingEntity actor) {
        return actor instanceof TamableAnimal pet && pet.isTame()
                && (pet.getType() == EntityTypes.CAT || pet.getType() == EntityTypes.WOLF || pet.getType() == EntityTypes.PARROT);
    }

    static void leftVillage(ServerLevel level, LivingEntity actor) {
        if (!isPet(actor) && !(actor instanceof ServerPlayer player && (player.getShoulderParrotLeft().isPresent()
                || player.getShoulderParrotRight().isPresent()))) return;
        if (Humor.active(RULE) && Villages.get(level).at(actor.blockPosition(), 0, village -> village.region().equals(REGION)).isPresent()) return;
        if (actor instanceof ServerPlayer player) {
            var access = (ShoulderAccess) player;
            clearShoulderVisit(player.getShoulderEntityLeft(), access::regionalMemes$left);
            clearShoulderVisit(player.getShoulderEntityRight(), access::regionalMemes$right);
        } else actor.getPersistentData().remove(VISIT);
    }

    private static void clearShoulderVisit(CompoundTag shoulder, java.util.function.Consumer<CompoundTag> setter) {
        if (!shoulder.getCompoundOrEmpty("NeoForgeData").contains(VISIT)) return;
        var updated = shoulder.copy();
        updated.getCompoundOrEmpty("NeoForgeData").remove(VISIT);
        setter.accept(updated);
    }

    private static void visit(Meme.Context context) {
        if (context.actor() instanceof ServerPlayer player) {
            var access = (ShoulderAccess) player;
            if (player.getShoulderParrotLeft().isPresent()) {
                visitShoulder(context, player, player.getShoulderEntityLeft(), access::regionalMemes$left);
            }
            if (player.getShoulderParrotRight().isPresent()) {
                visitShoulder(context, player, player.getShoulderEntityRight(), access::regionalMemes$right);
            }
        } else if (context.actor() instanceof TamableAnimal pet && isPet(pet)) {
            var data = pet.getPersistentData();
            var previous = data.getCompoundOrEmpty(VISIT);
            var updated = overnight(context, pet, previous);
            if (updated == null) pet.discard();
            else if (!updated.equals(previous)) data.put(VISIT, updated);
        }
    }

    private static void visitShoulder(Meme.Context context, ServerPlayer player, CompoundTag shoulder,
            java.util.function.Consumer<CompoundTag> setter) {
        var previous = shoulder.getCompoundOrEmpty("NeoForgeData").getCompoundOrEmpty(VISIT);
        var updated = overnight(context, player, previous);
        if (updated == null) setter.accept(new CompoundTag());
        else if (!updated.equals(previous)) {
            var copy = shoulder.copy();
            var data = copy.getCompoundOrEmpty("NeoForgeData");
            data.put(VISIT, updated);
            copy.put("NeoForgeData", data);
            setter.accept(copy);
        }
    }

    private static CompoundTag overnight(Meme.Context context, LivingEntity target, CompoundTag previous) {
        var level = context.level();
        var village = context.village();
        String villageKey = level.dimension().identifier() + "/" + village.id().structure() + "/" + village.id().start().pack();
        boolean same = villageKey.equals(previous.getStringOr("village", ""));
        var visit = same ? previous.copy() : new CompoundTag();
        if (!same) {
            visit.putString("village", villageKey);
            gather(level, village, target);
        }
        long day = MemeEvents.day(level);
        long time = Math.floorMod(level.getOverworldClockTime(), MemeEvents.DAY);
        if (visit.getLongOr("night", Long.MIN_VALUE) == day - 1) {
            visit.remove("night");
            if (context.chance(.25)) {
                var loss = new CompoundTag();
                loss.putLong("day", day);
                village.setState(LOSS, loss);
                return null;
            }
        }
        if (time >= 12000) visit.putLong("night", day);
        return visit;
    }

    private static void gather(ServerLevel level, Village village, LivingEntity pet) {
        var watchers = level.getEntitiesOfClass(Villager.class, pet.getBoundingBox().inflate(8), villager ->
                villager.isAlive() && !villager.isSleeping() && !villager.isTrading() && village.contains(villager.blockPosition(), 0));
        watchers.sort(Comparator.comparingDouble(pet::distanceToSqr));
        for (int i = 0; i < Math.min(watchers.size(), 3); i++) {
            var villager = watchers.get(i);
            villager.getBrain().setMemoryWithExpiry(MemoryModuleType.WALK_TARGET, new WalkTarget(pet, .65F, 2), 100);
            villager.getBrain().setMemoryWithExpiry(MemoryModuleType.LOOK_TARGET, new EntityTracker(pet, true), 100);
            if (i < 2) HumorSpeech.say(level, villager, LINE + (i == 0 ? "pet" : "food"), 100);
        }
    }

    private static void soup(Meme.Context context) {
        var villager = context.speaker();
        long day = MemeEvents.day(context.level());
        if (villager == null || !villager.getVillagerData().profession().is(VillagerProfession.BUTCHER)
                || context.village().state(LOSS).getLongOr("day", Long.MIN_VALUE) != day) return;
        var data = villager.getPersistentData();
        var stock = data.getCompoundOrEmpty(STOCK);
        int uses = stock.getLongOr("day", Long.MIN_VALUE) == day ? stock.getIntOr("uses", 0) : 0;
        var offer = new MerchantOffer(new ItemCost(Items.EMERALD, 3), Optional.empty(),
                new ItemStack(HumorItems.LAOHUO_SOUP.get()), uses, 4, 1, 0);
        context.trade().additions.add(new HumorTrades.AdditionalOffer(offer, day, () -> {
            var updated = new CompoundTag();
            updated.putLong("day", day);
            updated.putInt("uses", offer.getUses());
            data.put(STOCK, updated);
        }));
        HumorSpeech.say(context.level(), villager, LINE + "soup", 100);
    }

    private GuangdongPets() {}
}
