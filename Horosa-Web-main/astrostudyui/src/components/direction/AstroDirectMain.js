import { Component } from 'react';
import { Row, Col, Tabs, Input, Button, } from 'antd';
import AstroPrimaryDirection from '../astro/AstroPrimaryDirection';
import AstroZR from '../astro/AstroZR';
import AstroFirdaria from '../astro/AstroFirdaria';
import AstroSolarReturn from '../astro/AstroSolarReturn';
import AstroLunarReturn from '../astro/AstroLunarReturn';
import AstroGivenYear from '../astro/AstroGivenYear';
import AstroSolarArc from '../astro/AstroSolarArc';
import AstroProfection from '../astro/AstroProfection';

const TabPane = Tabs.TabPane;

class AstroDirectMain extends Component{

	constructor(props) {
		super(props);

		this.state = {
			currentTab: 'primarydirect',
			hook:{
				primarydirect:{
					fun: null
				},
				firdaria:{
					fun: null
				},
				profection:{
					fun: null
				},
				solararc:{
					fun: null
				},
				solarreturn:{
					fun: null
				},
				lunarreturn:{
					fun: null
				},
				givenyear:{
					fun: null
				},
				zodialrelease:{
					fun: null
				},
	
			},
		};

		this.changeTab = this.changeTab.bind(this);

		if(this.props.hook){
			this.props.hook.fun = (chartobj)=>{
				let hook = this.state.hook;
				if(hook[this.state.currentTab].fun){
					hook[this.state.currentTab].fun(chartobj);
				}
			};
		}

	}

	changeTab(key){
		let hook = this.state.hook;
		this.setState({
			currentTab: key,
		}, ()=>{
			if(hook[key].fun){
				hook[key].fun(this.props.chartObj);
			}
			if(this.props.dispatch){
				this.props.dispatch({
					type: 'astro/save',
					payload: {
						currentSubTab: key,
					}
				})
			}
		});
	}

	render(){
		let height = this.props.height ? this.props.height : 760;
		height = height - 20;

		return (
			<div>
				<Tabs 
					defaultActiveKey={this.state.currentTab} tabPosition='right'
					onChange={this.changeTab}
					style={{ height: height }}
				>
					<TabPane tab="主/界限法" key="primarydirect">
						<AstroPrimaryDirection  
							value={this.props.chartObj} height={height}
						/>
					</TabPane>

					<TabPane tab="黄道星释" key="zodialrelease">
						<AstroZR  
							value={this.props.chartObj} 
							height={this.props.height} 
							chartDisplay={this.props.chartDisplay}
							planetDisplay={this.props.planetDisplay}
							lotsDisplay={this.props.lotsDisplay}
							hook={this.state.hook.zodialrelease}
						/>
					</TabPane>

					<TabPane tab="法达星限" key="firdaria">
						<AstroFirdaria 
							value={this.props.chartObj} 
							height={height}
						/>
					</TabPane>

					<TabPane tab="小限法" key="profection">
						<AstroProfection 
							value={this.props.chartObj} 
							height={height} 
							chartDisplay={this.props.chartDisplay}
							planetDisplay={this.props.planetDisplay}
							lotsDisplay={this.props.lotsDisplay}
							hook={this.state.hook.profection} 
						/>

					</TabPane>

					<TabPane tab="太阳弧" key="solararc">
						<AstroSolarArc 
							value={this.props.chartObj} 
							height={height} 
							chartDisplay={this.props.chartDisplay}
							planetDisplay={this.props.planetDisplay}
							lotsDisplay={this.props.lotsDisplay}
							hook={this.state.hook.solararc} 
						/>

					</TabPane>

					<TabPane tab="太阳返照" key="solarreturn">
						<AstroSolarReturn 
							value={this.props.chartObj} 
							height={height} 
							chartDisplay={this.props.chartDisplay}
							planetDisplay={this.props.planetDisplay}
							lotsDisplay={this.props.lotsDisplay}
							hook={this.state.hook.solarreturn} 
						/>
					</TabPane>

					<TabPane tab="月亮返照" key="lunarreturn">
						<AstroLunarReturn 
							value={this.props.chartObj} 
							height={height} 
							chartDisplay={this.props.chartDisplay}
							planetDisplay={this.props.planetDisplay}
							lotsDisplay={this.props.lotsDisplay}
							hook={this.state.hook.lunarreturn} 
						/>
					</TabPane>

					<TabPane tab="流年法" key="givenyear">
						<AstroGivenYear 
							value={this.props.chartObj} 
							height={height} 
							chartDisplay={this.props.chartDisplay}
							planetDisplay={this.props.planetDisplay}
							lotsDisplay={this.props.lotsDisplay}
							hook={this.state.hook.givenyear} 
						/>
					</TabPane>

				</Tabs>
			</div>
		);
	}
}

export default AstroDirectMain;
