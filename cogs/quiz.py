import discord
from discord import app_commands
from discord.ext import commands
from discord.ui import View, Button
from utils import supabase_client as db


class Quiz(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    # Slash command: Start a quiz
    @app_commands.command(
        name="quiz", description="Start a quiz with a given question ID"
    )
    @app_commands.describe(q_id="ID of the question to start quiz")
    async def quiz(self, interaction: discord.Interaction, q_id: int):
        try:
            await interaction.response.defer()

            q = db.get_question(q_id)
            if not q:
                return await interaction.followup.send(
                    "❌ Question not found.", ephemeral=True
                )

            embed = discord.Embed(
                description=f"**📊 {q['question']}**\n\nSelect your answer below:",
                color=0x028DFC,
            )
            embed.add_field(
                name="Options",
                value=f"🇦 {q['option_a']}\n🇧 {q['option_b']}\n🇨 {q['option_c']}\n🇩 {q['option_d']}",
                inline=False,
            )

            view = QuizView(q_id, q)
            await interaction.followup.send(embed=embed, view=view)
        except Exception as e:
            await interaction.followup.send(
                f"❌ Error while creating quiz: {e}", ephemeral=True
            )

    # Slash command: Show quiz stats
    @app_commands.command(
        name="stats", description="Show quiz stats for a given question ID"
    )
    @app_commands.describe(q_id="ID of the question")
    async def stats(self, interaction: discord.Interaction, q_id: int):
        try:
            await interaction.response.defer(ephemeral=True)

            q = db.get_question(q_id)
            if not q:
                return await interaction.followup.send(
                    "❌ Question not found.", ephemeral=True
                )

            # Check if the user is the creator OR the bot owner
            if (
                str(interaction.user.id) != q["creator_id"]
                and interaction.user.id != self.bot.owner_id
            ):
                return await interaction.followup.send(
                    "❌ Only the quiz creator can view these stats.",
                    ephemeral=True,
                )

            correct, total = db.get_stats(q_id)
            embed = discord.Embed(
                title=f"📈 Stats for Question ID {q_id}",
                description=q["question"],
                color=0x028DFC,
            )
            embed.add_field(name="Total Attempts", value=str(total), inline=True)
            embed.add_field(name="Correct Answers", value=str(correct), inline=True)
            embed.add_field(
                name="Accuracy",
                value=f"{(correct/total*100 if total>0 else 0):.2f}%",
                inline=True,
            )

            await interaction.followup.send(embed=embed)

        except Exception as e:
            await interaction.followup.send(
                f"❌ Error while fetching stats: {e}", ephemeral=True
            )

    # Slash command: Add a new question
    @app_commands.command(name="add_question", description="Create a new quiz question")
    async def create_quiz(
        self,
        interaction: discord.Interaction,
        question: str,
        option_a: str,
        option_b: str,
        option_c: str,
        option_d: str,
        correct: int,
        explanation: str,
    ):
        if correct < 1 or correct > 4:
            return await interaction.response.send_message(
                "❌ Correct option must be 1–4.", ephemeral=True
            )

        correct_letter = ["A", "B", "C", "D"][correct - 1]

        try:
            await interaction.response.defer(ephemeral=True)

            result = db.add_question(
                question,
                option_a,
                option_b,
                option_c,
                option_d,
                correct_letter,
                explanation,
                interaction.user.id,
            )
            q_id = result.data[0]["id"] if result.data else "?"

            await interaction.followup.send(
                f"✅ Quiz created (ID: {q_id}):\n**{question}**\n"
                f"🇦 {option_a}\n🇧 {option_b}\n🇨 {option_c}\n🇩 {option_d}\n"
                f"Correct: {correct_letter}\nExplanation: {explanation}",
                ephemeral=True,
            )
        except Exception as e:
            await interaction.followup.send(
                f"❌ Error creating quiz: {e}", ephemeral=True
            )


class QuizView(View):
    def __init__(self, q_id, question_data):
        super().__init__(timeout=None)  # Keep active indefinitely
        self.q_id = q_id
        self.q = question_data

        # Create buttons for A-D
        for emoji, option in zip(["🇦", "🇧", "🇨", "🇩"], ["A", "B", "C", "D"]):
            self.add_item(
                QuizButton(label=emoji, choice=option, q_id=q_id, q=question_data)
            )


class QuizButton(Button):
    def __init__(self, label, choice, q_id, q):
        super().__init__(style=discord.ButtonStyle.primary, label=label)
        self.choice = choice
        self.q_id = q_id
        self.q = q

    async def callback(self, interaction: discord.Interaction):
        # Acknowledge the interaction immediately to prevent "Interaction failed"
        await interaction.response.defer(ephemeral=True)

        user_id = interaction.user.id

        try:
            is_correct = self.choice == self.q["correct_option"]

            # New check: See if the user has already voted for this specific option
            if not db.has_voted_for_option(self.q_id, user_id, self.choice):
                # Record the response in the database
                db.record_response(self.q_id, user_id, self.choice, is_correct)

            correct_answers, total_answers = db.get_stats(self.q_id)
            incorrect_answers = total_answers - correct_answers

            if is_correct:
                response_message = (
                    f"🎉 **Correct!** ✅\n"
                    f"**Explanation:** {self.q['explanation']}\n\n"
                    f"📊 **Quiz Stats**\n"
                    f"👍 **{correct_answers}** answered correctly\n"
                    f"👎 **{incorrect_answers}** answered incorrectly"
                )
            else:
                response_message = (
                    f"❌ **Incorrect.** Try again.\n\n"
                    f"**Explanation:** {self.q['explanation']}\n\n"
                    f"📊 **Quiz Stats**\n"
                    f"👍 **{correct_answers}** answered correctly\n"
                    f"👎 **{incorrect_answers}** answered incorrectly"
                )

            await interaction.followup.send(response_message, ephemeral=True)

        except Exception as e:
            # Catch any exception and send an error message
            await interaction.followup.send(
                f"❌ Error while adding vote: {e}", ephemeral=True
            )


async def setup(bot: commands.Bot):
    await bot.add_cog(Quiz(bot))
