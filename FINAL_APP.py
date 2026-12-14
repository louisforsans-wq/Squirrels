"""
Name:    Louis Forsans
CS230:   Section 5
Data:    2018 Central Park Squirrel Census (central_park_squirrels_2018.csv)
URL:     [Link to your app, if posted]

Description:
This app helps a first-time Central Park visitor find squirrels to photograph.
It answers three questions:
  1. Where are squirrels of a certain fur color seen in the AM or PM?(map)
  2. What activities do adult or juvenile squirrels do most?(bar chart)
  3. Which park areas have the most squirrels that react to people
     a certain way?(table + bar chart)
"""

import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import base64


# Read the data and clean it
def load_data():
    #[INPUT_CHECK]
    # If the CSV missing show a message
    try:
        df = pd.read_csv("central_park_squirrels_2018.csv")
    except FileNotFoundError:
        st.error("Could not find central_park_squirrels_2018.csv. "
                 "Put it in the same folder as FINAL_APP.py.")
        return None
    # Remove rows that are missing a fur color
    df = df.dropna(subset=["primary_fur_color"])
    # Keep only rows where age is Adult or Juvenile
    df = df[(df["age"] == "Adult") | (df["age"] == "Juvenile")]
    return df

#[REUSE_FUNC]
# One function that draws every bar chart in the app.
# It is used on all three pages (Questions 1, 2 and 3).
def make_bar_chart(labels, values, title, color="green", ylabel="Number of Squirrels"):
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.bar(labels, values, color=color)
    ax.set_title(title)
    ax.set_ylabel(ylabel)
    st.pyplot(fig)


# Question 1: filter by fur color and time of day
def filter_squirrels(df, colors, shift="AM"):
    # Make a True/False list: True if the squirrel's color is one the user picked
    keep = []
    for color in df["primary_fur_color"]:
        keep.append(color in colors)
    df = df[keep]
    df = df[df["shift"] == shift]
    return df

def question_one(df):
    st.header("1. Where can I find squirrels of a certain color?")
    colors = st.multiselect("Pick fur colors", ["Gray", "Cinnamon", "Black"],
                            default=["Black", "Cinnamon"])
    shift = st.radio("Pick a time of day", ["AM", "PM"])
    #[INPUT_CHECK]
    # If no color is picked show message
    if len(colors) == 0:
        st.warning("Please pick at least one fur color to see the map.")
    else:
        result = filter_squirrels(df, colors, shift)
        st.write("Number of squirrels found:", len(result))
        st.map(result)

    #[LOOP_VS_PANDAS]
    # Question: How many squirrels of each fur color were seen in the park?
    # Loop and dictionary version
    loop_counts = {}
    for color in df["primary_fur_color"]:
        if color in loop_counts:
            loop_counts[color] = loop_counts[color] + 1
        else:
            loop_counts[color] = 1
    # Pandas version
    pandas_counts = df["primary_fur_color"].value_counts()
    # Confirm both give the same result
    same = True
    for color in loop_counts:
        if loop_counts[color] != pandas_counts[color]:
            same = False
    st.subheader("How many squirrels of each color are there?")
    make_bar_chart(list(loop_counts.keys()), list(loop_counts.values()),
                   "Squirrels Seen by Fur Color", color="sienna")
    st.write("Loop count and Pandas count match:", same)

# Question 2: percent of squirrels doing each activity
def get_activity_percents(df, age="Adult"):
    df = df[df["age"] == age]
    total = len(df)
    activities = ["running", "chasing", "climbing", "eating", "foraging"]
    percents = []
    for activity in activities:
        count = df[activity].sum()
        percent = round(count / total * 100, 1)
        percents.append(percent)
    return activities, percents
def question_two(df):
    st.header("2. What are the squirrels usually doing?")
    age = st.selectbox("Pick an age", ["Adult", "Juvenile"])
    activities, percents = get_activity_percents(df, age)
    #[LIST_COMP]
    # Turns the column names into nice chart labels, e.g. "running" -> "Running"
    labels = [activity.title() for activity in activities]
    make_bar_chart(labels, percents,
                   "Percent of " + age + " Squirrels Doing Each Activity",
                   ylabel="Percent of Squirrels")
    st.write("Note: a squirrel can do more than one activity at a time, "
             "so the percents add up to more than 100.")


#[REWRITE]
#
# def top_hectares(df, reaction_col, n=10):
#     """Count squirrels with this reaction per hectare and return the top n."""
#     matches = df[df[reaction_col]]
#     table = (matches.groupby("hectare")
#              .agg(squirrels=("unique_squirrel_id", "count"),
#                   lat=("lat", "mean"),
#                   lon=("lon", "mean"))
#              .sort_values("squirrels", ascending=False)
#              .head(n)
#              .reset_index())
#     return table

def count_top_hectares(df, column, top_n=10):
    # Step 1: keep only the squirrels that showed this reaction (True in the column)
    matches = df[df[column] == True]
    # Step 2: count the squirrels in each hectare with a loop and a dictionary
    hectare_counts = {}
    for hectare in matches["hectare"]:
        if hectare in hectare_counts:
            hectare_counts[hectare] = hectare_counts[hectare] + 1
        else:
            hectare_counts[hectare] = 1
    # Step 3: turn the dictionary into a table with two columns
    counts = pd.DataFrame({"hectare": list(hectare_counts.keys()),
                           "squirrels": list(hectare_counts.values())})
    # Step 4: sort the table from highest to lowest
    counts = counts.sort_values("squirrels", ascending=False)
    # Step 5: keep only the top N hectares
    counts = counts.head(top_n)
    # Step 6: send the table back to the page that asked for it
    return counts


# Question 3: top hectares (park areas) for a reaction to people
def question_three(df):
    st.header("3. Where are squirrels friendliest or shyest?")
    #[DICT_DRIVEN]
    # These dictionaries drive the dropdown choices, the column used,
    # the chart color, and the tip shown to the user.
    reaction_columns = {"Approach people": "approaches",
                        "Ignore people": "indifferent",
                        "Run from people": "runs_from"}
    reaction_colors = {"Approach people": "green",
                       "Ignore people": "gray",
                       "Run from people": "red"}
    reaction_tips = {"Approach people": "Good spots for close-up photos.",
                     "Ignore people": "Squirrels here will keep doing their thing.",
                     "Run from people": "Bring a zoom lens for these areas."}

    choice = st.selectbox("Pick a reaction", list(reaction_columns.keys()))
    column = reaction_columns[choice]
    st.write(reaction_tips[choice])

    #[INPUT_CHECK]
    # The user types a number. Check that it is a whole number between 5 and 20.
    top_text = st.text_input("How many park areas to show? (5 to 20)", "10")
    try:
        top_n = int(top_text)
    except ValueError:
        st.error("'" + top_text + "' is not a whole number. Showing the top 10 instead.")
        top_n = 10

    if top_n < 5 or top_n > 20:
        st.warning("Please pick a number from 5 to 20. Showing the top 10 instead.")
        top_n = 10

    counts = count_top_hectares(df, column, top_n)

    st.write("Park areas (hectares) where the most squirrels", choice.lower() + ":")
    st.dataframe(counts, hide_index=True)

    # Put the two columns into plain lists
    hectares = list(counts["hectare"])
    numbers = list(counts["squirrels"])

    make_bar_chart(hectares, numbers,
                   "Top " + str(top_n) + " Park Areas: Squirrels That " + choice,
                   color=reaction_colors[choice])

    #[MANUAL_CALC]
    # Find the busiest park area with my own loop
    max_count = 0
    max_hectare = ""
    for i in range(len(numbers)):
        if numbers[i] > max_count:
            max_count = numbers[i]
            max_hectare = hectares[i]

    # Compare my loop's answer with .max()
    st.write("Busiest area:", max_hectare, "with", max_count, "squirrels.")
    st.write("My loop's maximum matches .max():", max_count == counts["squirrels"].max())


# Use a picture as the app's background (made with AI)
def set_background(image_file):
    # Read the picture and turn it into text the web page can use
    file = open(image_file, "rb")
    image_text = base64.b64encode(file.read()).decode()
    file.close()

    css = """
        <style>
        .stApp {
            background-image: url("data:image/png;base64,""" + image_text + """");
            background-repeat: repeat;
            background-size: 200px auto;
        }
        .block-container {
            background-color: rgba(255, 255, 255, 0.85);
            border-radius: 10px;
            padding: 2rem;
        }
        .block-container h1, .block-container h2, .block-container h3,
        .block-container p, .block-container label,
        .block-container th, .block-container td {
            color: black !important;
        }
        </style>
    """
    st.markdown(css, unsafe_allow_html=True)


# Main program
def main():
    set_background("image.png")

    st.title("Central Park Squirrel Finder")
    st.write("Use the 2018 Squirrel Census to plan your squirrel photo trip!")

    df = load_data()

    # Only show the pages if the data loaded
    if df is not None:
        page = st.sidebar.radio("Pick a question",
                                ["Find by color", "Activities", "Reactions to people"])

        if page == "Find by color":
            question_one(df)
        elif page == "Activities":
            question_two(df)
        else:
            question_three(df)


main()