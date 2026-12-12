package dev.beatjap.skill;

import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import java.util.EnumMap;
import java.util.Map;
import net.minecraft.util.ExtraCodecs;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.player.Player;

public record SkillProgress(int experience, Map<Skill, Integer> allocation) {
    public static final int LIMIT = 20;
    static final SkillProgress EMPTY = new SkillProgress(0, Map.of());
    static final MapCodec<SkillProgress> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
            ExtraCodecs.NON_NEGATIVE_INT.fieldOf("experience").forGetter(SkillProgress::experience),
            Codec.unboundedMap(Skill.CODEC, Codec.intRange(1, Skill.LIMIT)).fieldOf("allocation")
                    .forGetter(SkillProgress::allocation)
    ).apply(instance, SkillProgress::new));

    public SkillProgress {
        allocation = Map.copyOf(allocation);
    }

    /** Server player or the local client's own synchronized snapshot. */
    public static SkillProgress get(Player player) {
        var data = player.getExistingDataOrNull(Skills.PROGRESS);
        return data == null ? EMPTY : data;
    }

    public static int cost(int n) {
        return Skills.COEFFICIENT.get() * n * n;
    }

    static int sumOfSquares(int n) {
        return n * (n + 1) * (2 * n + 1) / 6;
    }

    public static int required(int points) {
        return Skills.COEFFICIENT.get() * sumOfSquares(points);
    }

    public int earned() {
        int points = 0;
        while (points < LIMIT && experience >= required(points + 1)) points++;
        return points;
    }

    public int toNext() {
        int points = earned();
        return points == LIMIT ? 0 : required(points + 1) - experience;
    }

    public int spent() {
        return allocation.values().stream().mapToInt(Integer::intValue).sum();
    }

    public int available() {
        return earned() - spent();
    }

    public int points(Skill skill) {
        return allocation.getOrDefault(skill, 0);
    }

    int bonus(Skill skill) {
        return skill.bonus(points(skill));
    }

    SkillProgress invest(Skill skill) {
        var updated = new EnumMap<Skill, Integer>(Skill.class);
        updated.putAll(allocation);
        updated.merge(skill, 1, Integer::sum);
        return new SkillProgress(experience, updated);
    }

    public double gunDamageMultiplier() {
        return (100 + bonus(Skill.GUN_DAMAGE)) / 100.0;
    }

    /** Additional full-strength primary hit damage, above vanilla Strength. */
    public static int meleeBonus(Player player) {
        return Math.max(0, get(player).bonus(Skill.MELEE_DAMAGE) - strength(player));
    }

    /** For attacks that do not include the player's attack damage attribute. */
    public static int flatMeleeBonus(Player player) {
        return Math.max(get(player).bonus(Skill.MELEE_DAMAGE), strength(player));
    }

    private static int strength(Player player) {
        var strength = player.getEffect(MobEffects.STRENGTH);
        return strength == null ? 0 : 3 * (strength.getAmplifier() + 1);
    }

    public double reloadTimeMultiplier() {
        return (100 - bonus(Skill.RELOAD)) / 100.0;
    }

    public double recoilMultiplier() {
        return (100 - bonus(Skill.STEADINESS)) / 100.0;
    }

    public double spreadMultiplier() {
        return (100 - Skill.spreadReduction(points(Skill.STEADINESS))) / 100.0;
    }

    public double suppressionDurationMultiplier() {
        return (100 - bonus(Skill.SUPPRESSION)) / 100.0;
    }
}
